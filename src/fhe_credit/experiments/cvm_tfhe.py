"""Concrete ML precision sweep and bounded encrypted checks on corrected CVM data."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from ..run_manifest import write_json_atomic


FEATURES = ["ni_ta", "liabilities_ta", "ca_cl"]


def errors(value, reference) -> dict:
    difference = np.asarray(value).reshape(-1) - np.asarray(reference).reshape(-1)
    return {"mae": float(np.abs(difference).mean()), "max_abs": float(np.abs(difference).max())}


def selected_indices(scores: np.ndarray, thresholds: np.ndarray) -> tuple[list[int], dict]:
    """Select rank strata and training-defined threshold neighborhoods deterministically."""
    indices: set[int] = set()
    ordered = np.argsort(scores, kind="stable")
    for part in np.array_split(ordered, 3):
        for rank in (0, len(part) // 2, len(part) - 1):
            indices.add(int(part[rank]))
    for threshold in thresholds:
        indices.add(int(np.argmin(np.abs(scores - threshold))))
    selected = sorted(indices)
    return selected, {"rule": "minimum, median and maximum of each 2024 score tercile; nearest to zero and 2023 score quartiles; stable original-row tie rule",
                      "thresholds": thresholds.tolist(), "n_effective": len(selected)}


def run_tfhe(config: dict, output_directory: Path) -> list[str]:
    from concrete.ml import __version__ as concrete_version
    from concrete.ml.sklearn import LinearRegression as ConcreteLinearRegression

    paths = config["_resolved_input_paths"]
    train = pd.read_csv(paths["accounting_2023"])
    test = pd.read_csv(paths["accounting_2024"])
    X_train = train[FEATURES].to_numpy(float)
    X_test = test[FEATURES].to_numpy(float)
    source = LinearRegression()
    source.coef_ = np.array([-4.5, 5.7, -0.004])
    source.intercept_ = -4.3
    source.n_features_in_ = 3
    reference = source.predict(X_test)
    if not np.allclose(reference, test.score_direct_affine.to_numpy(float), rtol=0, atol=1e-10):
        raise ValueError("affine source differs from accounting score")
    thresholds = np.r_[0, np.quantile(train.score_corrected, [.25, .5, .75])]
    chosen, coverage = selected_indices(reference, thresholds)
    coverage["n_population"] = len(X_test)
    coverage["selected_indices"] = chosen
    coverage["leaf_coverage"] = "not applicable: affine model has no leaves"
    sweep = {}
    for bits in range(3, 13):
        model = ConcreteLinearRegression.from_sklearn_model(source, X_train, n_bits=bits)
        adapted = np.asarray(model.predict(X_test, fhe="disable")).reshape(-1)
        quantizer = model.input_quantizers[0]
        quantized_input = quantizer.dequant(quantizer.quant(X_test))
        input_only = source.predict(quantized_input)
        sweep[str(bits)] = {
            "n_bits": bits, "reference_vs_adapted": errors(adapted, reference),
            "reference_vs_quantized_input_only": errors(input_only, reference),
            "quantized_input_only_vs_adapted": errors(adapted, input_only),
            "input_quantizer": {name: float(getattr(quantizer, name)) for name in ("rmin", "rmax", "scale", "zero_point", "offset")},
        }
    encrypted_runs = []
    for p_error in (0.001, 0.00001):
        model = ConcreteLinearRegression.from_sklearn_model(source, X_train, n_bits=8)
        started = time.perf_counter(); circuit = model.compile(X_train, p_error=p_error)
        compilation = time.perf_counter() - started
        X_selected = X_test[chosen]
        adapted = np.asarray(model.predict(X_selected, fhe="disable")).reshape(-1)
        simulated = np.asarray(model.predict(X_selected, fhe="simulate")).reshape(-1)
        started = time.perf_counter(); fhe = np.asarray(model.predict(X_selected, fhe="execute")).reshape(-1)
        execution = time.perf_counter() - started
        encrypted_runs.append({
            "n_bits": 8, "requested_p_error": p_error,
            "effective_p_error": getattr(circuit, "p_error", None),
            "effective_global_p_error": getattr(circuit, "global_p_error", None),
            "n_samples": len(chosen), "compile_seconds": compilation, "execute_total_seconds": execution,
            "adaptation": errors(adapted, reference[chosen]),
            "simulation": errors(simulated, adapted),
            "cryptographic": errors(fhe, simulated),
            "total": errors(fhe, reference[chosen]),
            "exact_simulation_agreement_count": int(np.sum(fhe == simulated)),
        })
    write_json_atomic(output_directory / "tfhe_results.json", {
        "concrete_ml_version": concrete_version,
        "reference": "direct fixed affine function on corrected accounting ratios",
        "n_calibration_2023": len(X_train), "n_evaluation_2024": len(X_test),
        "features": FEATURES, "coefficients": source.coef_.tolist(), "intercept": source.intercept_,
        "calibration_quantiles": {name: np.quantile(X_train[:, index], [0, .01, .5, .99, 1]).tolist() for index, name in enumerate(FEATURES)},
        "evaluation_quantiles": {name: np.quantile(X_test[:, index], [0, .01, .5, .99, 1]).tolist() for index, name in enumerate(FEATURES)},
        "coverage": coverage, "precision_sweep": sweep, "encrypted_runs": encrypted_runs,
    })
    return ["tfhe_results.json"]
