"""Paired Concrete ML p_error sensitivity using one persisted N01 model and split."""
from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
from concrete.ml.sklearn import DecisionTreeClassifier

from ..run_manifest import write_json_atomic


def comparison(value, baseline) -> dict:
    delta = np.asarray(value) - np.asarray(baseline)
    return {"mae": float(np.abs(delta).mean()), "max_abs": float(np.abs(delta).max()),
            "nonzero_count_at_1e_12": int(np.sum(np.abs(delta) > 1e-12))}


def run_sensitivity(config: dict, output_directory: Path) -> list[str]:
    paths = config["_resolved_input_paths"]
    data = np.load(paths["prepared_dataset"])
    source = joblib.load(paths["sklearn_model"])
    source_fidelity = json.loads(Path(paths["source_fidelity"]).read_text(encoding="utf-8"))
    indices = np.asarray(source_fidelity["fhe_execute"]["selection"]["selected_indices"], dtype=int)
    X_train = data["X_train"]
    X_test = data["X_test"]
    calibration = X_train[np.random.default_rng(config["parameters"]["seed"]).choice(len(X_train), 1000, replace=False)]
    selected = X_test[indices]
    simulation_rows = X_test[:1000]
    runs = []
    for p_error in config["parameters"]["p_error_values"]:
        model = DecisionTreeClassifier.from_sklearn_model(source, X=calibration, n_bits=8)
        started = time.perf_counter(); circuit = model.compile(calibration, p_error=p_error)
        compile_time = time.perf_counter() - started
        q_simulation = model.predict_proba(simulation_rows, fhe="disable")[:, 1]
        sim = model.predict_proba(simulation_rows, fhe="simulate")[:, 1]
        q_selected = model.predict_proba(selected, fhe="disable")[:, 1]
        sim_selected = model.predict_proba(selected, fhe="simulate")[:, 1]
        started = time.perf_counter(); fhe = model.predict_proba(selected, fhe="execute")[:, 1]
        execute_time = time.perf_counter() - started
        runs.append({
            "requested_p_error": p_error, "effective_p_error": getattr(circuit, "p_error", None),
            "effective_global_p_error": getattr(circuit, "global_p_error", None),
            "n_simulation": len(simulation_rows), "n_fhe": len(selected),
            "compile_seconds": compile_time, "execute_total_seconds": execute_time,
            "simulation_minus_quantized": comparison(sim, q_simulation),
            "selected_simulation_minus_quantized": comparison(sim_selected, q_selected),
            "fhe_minus_quantized": comparison(fhe, q_selected),
            "fhe_minus_simulation": comparison(fhe, sim_selected),
        })
    write_json_atomic(output_directory / "sensitivity.json", {
        "source_run_id": config["parameters"]["source_run_id"],
        "sample_indices": indices.tolist(), "n_bits": 8,
        "calibration_seed": config["parameters"]["seed"],
        "runs": runs,
        "interpretation_limit": "observed differences on finite samples; no cryptographic failure probability estimate",
    })
    return ["sensitivity.json"]
