import numpy as np

from app.ml.drift import compute_drift_report, compute_psi


def test_compute_psi_identical_distributions_near_zero():
    rng = np.random.default_rng(42)
    data = rng.normal(0, 1, 1000)
    psi = compute_psi(data, data)
    assert psi < 0.01


def test_compute_psi_different_distributions_positive():
    rng = np.random.default_rng(42)
    ref = rng.normal(0, 1, 1000)
    cur = rng.normal(3, 1, 1000)
    psi = compute_psi(ref, cur)
    assert psi > 0.1


def test_compute_drift_report_returns_list():
    reference_stats = {
        "tenure": {"mean": 32.0, "std": 24.0},
        "MonthlyCharges": {"mean": 64.0, "std": 30.0},
    }
    current_data = [
        {"tenure": 30, "MonthlyCharges": 60},
        {"tenure": 35, "MonthlyCharges": 70},
        {"tenure": 28, "MonthlyCharges": 55},
    ]
    report = compute_drift_report(
        reference_stats, current_data, ["tenure", "MonthlyCharges"]
    )
    assert isinstance(report, list)
    for entry in report:
        assert "feature_name" in entry
        assert "psi_value" in entry
        assert "drift_detected" in entry
