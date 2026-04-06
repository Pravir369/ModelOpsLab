import numpy as np
import pytest

from app.ml.drift import compute_drift_report, compute_psi


class TestComputePsi:
    def test_identical_distributions_near_zero(self):
        rng = np.random.default_rng(0)
        data = rng.normal(50, 10, size=500)
        psi = compute_psi(data, data.copy())
        assert psi < 0.01

    def test_different_distributions_positive(self):
        rng = np.random.default_rng(0)
        ref = rng.normal(50, 10, size=500)
        cur = rng.normal(80, 10, size=500)
        psi = compute_psi(ref, cur)
        assert psi > 0.1


class TestComputeDriftReport:
    def test_returns_list(self):
        reference_stats = {
            "tenure": {"mean": 32.0, "std": 24.0},
            "MonthlyCharges": {"mean": 65.0, "std": 30.0},
            "TotalCharges": {"mean": 2280.0, "std": 2260.0},
            "SeniorCitizen": {"mean": 0.16, "std": 0.37},
        }
        current_data = [
            {"tenure": 10, "MonthlyCharges": 70.0, "TotalCharges": 700.0, "SeniorCitizen": 0},
            {"tenure": 50, "MonthlyCharges": 90.0, "TotalCharges": 4500.0, "SeniorCitizen": 1},
            {"tenure": 30, "MonthlyCharges": 50.0, "TotalCharges": 1500.0, "SeniorCitizen": 0},
        ]
        feature_columns = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]

        report = compute_drift_report(reference_stats, current_data, feature_columns)
        assert isinstance(report, list)
        for entry in report:
            assert "feature_name" in entry
            assert "psi_value" in entry
            assert "drift_detected" in entry
