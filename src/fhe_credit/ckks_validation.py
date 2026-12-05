"""Reusable, dependency-light measurements for CKKS validation runs.

The cryptographic library is intentionally imported by the experiment adapter, not
here, so these fidelity calculations remain testable in the base environment.
"""
from __future__ import annotations

from typing import Any

import numpy as np


def error_summary(observed: Any, reference: Any) -> dict[str, float | int]:
    """Summarize paired numerical errors without assigning predictive semantics."""
    observed_array = np.asarray(observed, dtype=float)
    reference_array = np.asarray(reference, dtype=float)
    if observed_array.shape != reference_array.shape:
        raise ValueError("observed and reference outputs must have the same shape")
    errors = observed_array - reference_array
    absolute = np.abs(errors)
    return {
        "count": int(errors.size),
        "mae": float(np.mean(absolute)),
        "rmse": float(np.sqrt(np.mean(np.square(errors)))),
        "max_absolute_error": float(np.max(absolute)),
        "median_absolute_error": float(np.median(absolute)),
        "p95_absolute_error": float(np.percentile(absolute, 95)),
        "p99_absolute_error": float(np.percentile(absolute, 99)),
    }


def regression_quality(y_true: Any, prediction: Any) -> dict[str, float]:
    """Return predictive metrics separately from representation/execution fidelity."""
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

    return {
        "r2": float(r2_score(y_true, prediction)),
        "mae_to_target": float(mean_absolute_error(y_true, prediction)),
        "rmse_to_target": float(np.sqrt(mean_squared_error(y_true, prediction))),
    }


def relative_error(observed: Any, reference: Any, *, epsilon: float = 1e-12) -> dict[str, float | int]:
    """Report relative error only for reference values safely away from zero."""
    observed_array = np.asarray(observed, dtype=float)
    reference_array = np.asarray(reference, dtype=float)
    if observed_array.shape != reference_array.shape:
        raise ValueError("observed and reference outputs must have the same shape")
    usable = np.abs(reference_array) > epsilon
    if not np.any(usable):
        return {"count": 0, "mae_relative": float("nan"), "max_relative_error": float("nan")}
    values = np.abs((observed_array[usable] - reference_array[usable]) / reference_array[usable])
    return {"count": int(values.size), "mae_relative": float(np.mean(values)), "max_relative_error": float(np.max(values))}


def classification_quality(y_true: Any, probability: Any, label: Any) -> dict[str, float]:
    """Classification quality, separate from pairwise FHE numerical fidelity."""
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

    probability_array = np.asarray(probability, dtype=float)
    positive = probability_array[:, 1] if probability_array.ndim == 2 else probability_array
    return {
        "roc_auc": float(roc_auc_score(y_true, positive)),
        "average_precision": float(average_precision_score(y_true, positive)),
        "brier": float(brier_score_loss(y_true, positive)),
        "class_accuracy": float(np.mean(np.asarray(y_true) == np.asarray(label))),
    }
