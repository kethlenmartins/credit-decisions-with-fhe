"""Evaluate explicitly experimental fixed-capacity scenarios on persisted N01 data."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from scipy.stats import kendalltau, spearmanr
from concrete.ml import __version__ as concrete_ml_version
from concrete.ml.sklearn import DecisionTreeClassifier


FRACTIONS = (.10, .25, .50, .75, .90)


def sha256(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest


def ties(scores: np.ndarray) -> dict:
    _, counts = np.unique(scores, return_counts=True)
    return {"n_distinct_scores": len(counts), "n_tie_groups": int(np.sum(counts > 1)),
            "n_rows_in_tie_groups": int(np.sum(counts[counts > 1])),
            "largest_tie_group": int(counts.max())}


def selection(scores: np.ndarray, size: int) -> tuple[np.ndarray, dict]:
    order = np.lexsort((np.arange(len(scores)), scores))
    chosen = np.zeros(len(scores), dtype=bool)
    chosen[order[:size]] = True
    boundary = scores[order[size - 1]]
    group = scores == boundary
    return chosen, {"score": float(boundary), "group_size": int(group.sum()),
                    "selected_from_group": int(np.sum(chosen & group)),
                    "rejected_from_group": int(np.sum(~chosen & group)),
                    "split_tie": bool(np.any(chosen & group) and np.any(~chosen & group))}


def analyze(run_directory: Path) -> dict:
    data_path = run_directory / "prepared_dataset.npz"
    model_path = run_directory / "sklearn_model.joblib"
    data = np.load(data_path)
    source = joblib.load(model_path)
    X = data["X_test"]
    reference = source.predict_proba(X)[:, 1]
    calibration = data["X_train"][np.random.default_rng(42).choice(len(data["X_train"]), 1000, replace=False)]
    result = {"source_run_id": run_directory.name, "source_sha256": {
        "prepared_dataset.npz": sha256(data_path), "sklearn_model.joblib": sha256(model_path)},
        "concrete_ml_version": concrete_ml_version, "calibration_seed": 42,
        "calibration_size": len(calibration), "n_test": len(X),
        "scenarios": list(FRACTIONS), "scenario_status": "experimental, not observed bank policy",
        "approval_direction": "lower default-risk score first",
        "tie_rule": "ascending score, then original row index; exact floor(n*fraction) capacity",
        "reference_ties": ties(reference), "bits": {}}
    for bits in range(3, 13):
        quantized = DecisionTreeClassifier.from_sklearn_model(source, X=calibration, n_bits=bits).predict_proba(X, fhe="disable")[:, 1]
        row = {"ties": ties(quantized),
               "spearman": None if len(np.unique(quantized)) < 2 else float(spearmanr(reference, quantized).statistic),
               "kendall": None if len(np.unique(quantized)) < 2 else float(kendalltau(reference, quantized).statistic),
               "capacity": {}}
        for fraction in FRACTIONS:
            size = int(np.floor(len(X) * fraction))
            selected_reference, boundary_reference = selection(reference, size)
            selected_quantized, boundary_quantized = selection(quantized, size)
            overlap = int(np.sum(selected_reference & selected_quantized))
            union = int(np.sum(selected_reference | selected_quantized))
            row["capacity"][f"{fraction:.2f}"] = {
                "approved_count": size, "ddr": float(np.mean(selected_reference != selected_quantized)),
                "overlap_count": overlap, "overlap_at_k": overlap / size,
                "jaccard": overlap / union,
                "reference_boundary": boundary_reference,
                "quantized_boundary": boundary_quantized,
            }
        result["bits"][str(bits)] = row
    return result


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
