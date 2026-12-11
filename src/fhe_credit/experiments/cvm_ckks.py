"""CKKS execution of the corrected affine CVM function on all eligible 2024 rows."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from ..run_manifest import write_json_atomic


FEATURES = ["ni_ta", "liabilities_ta", "ca_cl"]


def error_summary(value: np.ndarray, reference: np.ndarray) -> dict:
    error = np.asarray(value).reshape(-1) - np.asarray(reference).reshape(-1)
    return {"mae": float(np.abs(error).mean()), "max_abs": float(np.abs(error).max()),
            "rmse": float(np.sqrt(np.mean(error * error)))}


def run_ckks(config: dict, output_directory: Path) -> list[str]:
    from ckksml import __version__ as ckksml_version
    from ckksml.sklearn import LinearRegression as CkksLinearRegression

    paths = config["_resolved_input_paths"]
    train = pd.read_csv(paths["accounting_2023"])
    test = pd.read_csv(paths["accounting_2024"])
    X_calibration = train[FEATURES].to_numpy(float)
    X_test = test[FEATURES].to_numpy(float)
    source = LinearRegression()
    source.coef_ = np.array([-4.5, 5.7, -0.004])
    source.intercept_ = -4.3
    source.n_features_in_ = 3
    reference = source.predict(X_test)
    if not np.allclose(reference, test.score_direct_affine.to_numpy(float), rtol=0, atol=1e-10):
        raise ValueError("direct affine reference differs from corrected accounting score")
    model = CkksLinearRegression.from_sklearn_model(source)
    start = time.perf_counter(); circuit = model.compile(X_calibration); compile_time = time.perf_counter() - start
    start = time.perf_counter(); model.keygen(); keygen_time = time.perf_counter() - start
    adapted = np.asarray(model.predict(X_test, fhe="disable")).reshape(-1)
    simulated = np.asarray(model.predict(X_test, fhe="simulate")).reshape(-1)
    start = time.perf_counter(); encrypted = np.asarray(model.predict(X_test, fhe="execute")).reshape(-1)
    execute_time = time.perf_counter() - start
    if len(encrypted) != len(X_test):
        raise ValueError("CKKS output length differs from eligible 2024 population")
    last = dict(model.last_run_)
    result = pd.DataFrame({
        "CD_CVM": test.CD_CVM, "reference": reference, "adapted_clear": adapted,
        "simulation": simulated, "fhe_decrypted": encrypted,
    })
    result.to_csv(output_directory / "ckks_predictions_2024.csv", index=False)
    write_json_atomic(output_directory / "ckks_results.json", {
        "n_calibration_2023": len(X_calibration), "n_eligible_2024": len(X_test),
        "features": FEATURES, "coefficients": source.coef_.tolist(), "intercept": source.intercept_,
        "ckksml_version": ckksml_version, "circuit": circuit.describe(),
        "last_run": last, "timings_seconds": {"compile": compile_time, "keygen": keygen_time,
                                          "execute_total": execute_time, "encrypt": last.get("encrypt"),
                                          "evaluate": last.get("server"), "decrypt": last.get("decrypt")},
        "errors": {"functional": error_summary(simulated, reference),
                   "cryptographic": error_summary(encrypted, simulated),
                   "total": error_summary(encrypted, reference)},
    })
    return ["ckks_predictions_2024.csv", "ckks_results.json"]
