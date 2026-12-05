import pytest

from src.fhe_credit.ckks_validation import classification_quality, error_summary, regression_quality, relative_error


def test_error_summary_reports_signed_pairwise_error_distribution():
    summary = error_summary([1.0, 4.0], [2.0, 2.0])
    assert summary["count"] == 2
    assert summary["mae"] == pytest.approx(1.5)
    assert summary["rmse"] == pytest.approx((2.5) ** 0.5)
    assert summary["max_absolute_error"] == pytest.approx(2.0)


def test_error_summary_rejects_unpaired_outputs():
    with pytest.raises(ValueError, match="same shape"):
        error_summary([1.0], [1.0, 2.0])


def test_regression_quality_is_distinct_from_fidelity():
    quality = regression_quality([1.0, 3.0], [1.0, 2.0])
    assert quality["mae_to_target"] == pytest.approx(0.5)
    assert quality["rmse_to_target"] == pytest.approx(2**-0.5)


def test_relative_error_uses_nonzero_reference_values():
    summary = relative_error([1.1, 2.0], [1.0, 0.0])
    assert summary["count"] == 1
    assert summary["mae_relative"] == pytest.approx(0.1)


def test_classification_quality_uses_positive_probability_column():
    quality = classification_quality([0, 1], [[.8, .2], [.1, .9]], [0, 1])
    assert quality["roc_auc"] == pytest.approx(1.0)
