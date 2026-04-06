"""Tests for app.ml.drift."""

import numpy as np

from app.ml.drift import compute_drift_report, compute_psi


def test_compute_psi_identical_distributions_near_zero():
    rng = np.random.default_rng(42)
    data = rng.normal(size=1000)
    psi = compute_psi(data, data)
    assert abs(psi) < 0.01


def test_compute_psi_different_distributions_positive():
    rng = np.random.default_rng(42)
    ref = rng.normal(0, 1, size=1000)
    cur = rng.normal(5, 1, size=1000)
    psi = compute_psi(ref, cur)
    assert psi > 0.2


def test_compute_drift_report_returns_list():
    reference_stats = {
        "tenure":          {"mean": 30.0, "std": 15.0, "min": 0, "max": 72, "nulls": 0},
        "MonthlyCharges":  {"mean": 60.0, "std": 20.0, "min": 18, "max": 120, "nulls": 0},
        "TotalCharges":    {"mean": 2000.0, "std": 1500.0, "min": 0, "max": 8000, "nulls": 0},
        "SeniorCitizen":   {"mean": 0.2, "std": 0.4, "min": 0, "max": 1, "nulls": 0},
    }

    current_data = [
        {"tenure": 5 * i, "MonthlyCharges": 40 + 5 * i,
         "TotalCharges": 200 * i, "SeniorCitizen": i % 2}
        for i in range(1, 21)
    ]

    feature_cols = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]
    report = compute_drift_report(reference_stats, current_data, feature_cols)

    assert isinstance(report, list)
    assert len(report) > 0
    for entry in report:
        assert "feature_name" in entry
        assert "psi_value" in entry
        assert "drift_detected" in entry
        assert isinstance(entry["psi_value"], float)
