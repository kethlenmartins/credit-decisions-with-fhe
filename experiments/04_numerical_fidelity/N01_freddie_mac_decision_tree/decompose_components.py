"""Verify and decompose N01 tree adaptation on the persisted real test split."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from onnx import numpy_helper
from concrete.ml import __version__ as concrete_ml_version
from concrete.ml.sklearn import DecisionTreeClassifier


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def route(tree, values: np.ndarray, thresholds: np.ndarray) -> np.ndarray:
    """Traverse sklearn topology with supplied feature values and thresholds."""
    node = np.zeros(len(values), dtype=np.int64)
    for _ in range(tree.max_depth + 1):
        active = np.flatnonzero(tree.children_left[node] != -1)
        if not len(active):
            return node
        current = node[active]
        feature = tree.feature[current]
        left = values[active, feature] <= thresholds[current]
        node[active] = np.where(left, tree.children_left[current], tree.children_right[current])
    if np.any(tree.children_left[node] != -1):
        raise AssertionError("tree traversal did not reach leaves")
    return node


def summarize(values: np.ndarray) -> dict:
    return {"mean_signed": float(np.mean(values)), "mae": float(np.mean(np.abs(values))),
            "max_abs": float(np.max(np.abs(values))), "nonzero_count_at_1e_12": int(np.sum(np.abs(values) > 1e-12))}


def analyze(run_directory: Path) -> dict:
    data_path = run_directory / "prepared_dataset.npz"
    model_path = run_directory / "sklearn_model.joblib"
    data = np.load(data_path)
    source = joblib.load(model_path)
    X = data["X_test"]
    calibration = data["X_train"][np.random.default_rng(42).choice(len(data["X_train"]), 1000, replace=False)]
    tree = source.tree_
    original_leaves = source.apply(X)
    original_probability = source.predict_proba(X)[:, 1]
    leaf_ids = np.flatnonzero(tree.children_left == -1)
    internal_ids = np.flatnonzero(tree.children_left != -1)
    original_leaf_values = np.zeros(tree.node_count)
    original_leaf_values[leaf_ids] = tree.value[leaf_ids, 0, 1] / tree.value[leaf_ids, 0].sum(axis=1)
    if not np.allclose(original_leaf_values[original_leaves], original_probability, atol=1e-15, rtol=0):
        raise AssertionError("sklearn leaf values differ from predict_proba")
    if not np.array_equal(route(tree, X.astype(np.float32), tree.threshold), original_leaves):
        raise AssertionError("manual original routing differs from sklearn.apply")
    output = {"source_run_id": run_directory.name, "source_sha256": {
        "prepared_dataset.npz": sha256(data_path), "sklearn_model.joblib": sha256(model_path)},
        "concrete_ml_version": concrete_ml_version, "calibration_seed": 42,
        "calibration_size": len(calibration), "n_test": len(X),
        "reference_leaf_ids": leaf_ids.tolist(),
        "meaning": "Exact identity only when reconstructed Concrete clear scores match predict_proba with atol=1e-12; input/threshold effects use four counterfactual routings on the same sklearn topology.",
        "bits": {}}
    for bits in range(3, 13):
        model = DecisionTreeClassifier.from_sklearn_model(source, X=calibration, n_bits=bits)
        initializers = {item.name: numpy_helper.to_array(item) for item in model.onnx_model_.graph.initializer}
        weight_1 = next(value for name, value in initializers.items() if "weight_1" in name)
        bias_1 = next(value for name, value in initializers.items() if "bias_1" in name).reshape(-1)
        weight_3 = next(value for name, value in initializers.items() if "weight_3" in name)
        features = weight_1.argmax(axis=1)
        if (weight_1.sum(axis=1) != 1).any() or not np.array_equal(features, tree.feature[internal_ids]):
            raise AssertionError(f"ONNX split order does not match sklearn topology at {bits} bits")
        if weight_3.shape != (1, 2, len(leaf_ids)):
            raise AssertionError(f"unexpected ONNX leaf tensor shape at {bits} bits")
        q_values = np.column_stack([quantizer.quant(X[:, index]) for index, quantizer in enumerate(model.input_quantizers)])
        dequantized = np.column_stack([quantizer.dequant(q_values[:, index]) for index, quantizer in enumerate(model.input_quantizers)])
        quantized_thresholds = np.zeros(tree.node_count, dtype=np.int64)
        quantized_thresholds[internal_ids] = bias_1
        dequantized_thresholds = tree.threshold.copy()
        for position, node_id in enumerate(internal_ids):
            dequantized_thresholds[node_id] = model.input_quantizers[features[position]].dequant(bias_1[position])
        input_only_leaf = source.apply(dequantized)
        threshold_only_leaf = route(tree, X.astype(np.float32), dequantized_thresholds)
        adapted_leaf = route(tree, q_values, quantized_thresholds)
        adapted_leaf_index = np.searchsorted(leaf_ids, adapted_leaf)
        if not np.array_equal(leaf_ids[adapted_leaf_index], adapted_leaf):
            raise AssertionError(f"adapted leaf is absent from sklearn topology at {bits} bits")
        quantized_leaf_values = model.output_quantizers[0].dequant(weight_3[0, 1, :])
        reconstructed = quantized_leaf_values[adapted_leaf_index]
        concrete = model.predict_proba(X, fhe="disable")[:, 1]
        residual = reconstructed - concrete
        validated = bool(np.max(np.abs(residual)) <= 1e-12)
        path_component = original_leaf_values[adapted_leaf] - original_leaf_values[original_leaves]
        leaf_component = reconstructed - original_leaf_values[adapted_leaf]
        input_component = original_leaf_values[input_only_leaf] - original_leaf_values[original_leaves]
        threshold_component = original_leaf_values[threshold_only_leaf] - original_leaf_values[original_leaves]
        interaction = path_component - input_component - threshold_component
        original_to_adapted = [
            {"original_leaf": int(before), "adapted_leaf": int(after), "n": int(count)}
            for (before, after), count in sorted(zip(*np.unique(np.column_stack([original_leaves, adapted_leaf]), axis=0, return_counts=True)), key=lambda item: tuple(item[0]))
        ]
        quantizers = []
        for index, quantizer in enumerate(model.input_quantizers):
            quantizers.append({"feature_index": index, "rmin": float(quantizer.rmin), "rmax": float(quantizer.rmax),
                               "scale": float(quantizer.scale), "zero_point": float(quantizer.zero_point),
                               "outside_calibration_range_count": int(np.sum((X[:, index] < quantizer.rmin) | (X[:, index] > quantizer.rmax)))})
        output["bits"][str(bits)] = {
            "verified_exact_decomposition": validated,
            "reconstructed_vs_concrete_max_abs": float(np.max(np.abs(residual))),
            "identity_residual_max_abs": float(np.max(np.abs(path_component + leaf_component - (concrete - original_probability)))),
            "n_original_to_adapted_leaf_changes": int(np.sum(original_leaves != adapted_leaf)),
            "fraction_original_to_adapted_leaf_changes": float(np.mean(original_leaves != adapted_leaf)),
            "n_input_only_leaf_changes": int(np.sum(original_leaves != input_only_leaf)),
            "n_threshold_only_leaf_changes": int(np.sum(original_leaves != threshold_only_leaf)),
            "components": {"path_or_leaf_change": summarize(path_component),
                           "quantized_leaf_value": summarize(leaf_component),
                           "input_only": summarize(input_component),
                           "threshold_only": summarize(threshold_component),
                           "input_threshold_interaction": summarize(interaction),
                           "total": summarize(concrete - original_probability)},
            "original_to_adapted_leaves": original_to_adapted,
            "leaf_values": [{"leaf_id": int(leaf), "original": float(original_leaf_values[leaf]),
                             "quantized_clear": float(quantized_leaf_values[index]),
                             "quantized_integer": int(weight_3[0, 1, index])}
                            for index, leaf in enumerate(leaf_ids)],
            "splits": [{"node_id": int(node), "feature_index": int(features[index]),
                        "original_threshold": float(tree.threshold[node]),
                        "quantized_threshold": int(bias_1[index]),
                        "dequantized_threshold": float(dequantized_thresholds[node])}
                       for index, node in enumerate(internal_ids)],
            "input_quantizers": quantizers,
            "output_quantizer": {"scale": float(model.output_quantizers[0].scale),
                                 "zero_point": float(model.output_quantizers[0].zero_point)},
        }
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.run_directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
