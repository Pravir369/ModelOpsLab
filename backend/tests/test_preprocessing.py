"""Tests for app.ml.preprocessing."""

import pandas as pd
import pytest

from app.ml.preprocessing import (
    _clean_total_charges,
    get_feature_names,
    preprocess_dataframe,
    preprocess_single_input,
)
from app.schemas.prediction import PredictionInput


@pytest.fixture()
def raw_churn_df(sample_csv_path):
    return pd.read_csv(sample_csv_path)


def test_clean_total_charges_handles_spaces(raw_churn_df):
    assert (raw_churn_df["TotalCharges"] == " ").any(), "fixture should contain a space value"
    cleaned = _clean_total_charges(raw_churn_df)
    assert cleaned["TotalCharges"].dtype == float
    assert (cleaned["TotalCharges"] >= 0).all()
    mask = raw_churn_df["TotalCharges"].astype(str).str.strip() == ""
    assert (cleaned.loc[mask, "TotalCharges"] == 0.0).all()


def test_preprocess_dataframe_returns_correct_shapes(raw_churn_df):
    X, y = preprocess_dataframe(raw_churn_df, target_col="Churn")
    assert len(X) == len(raw_churn_df)
    assert len(y) == len(raw_churn_df)
    assert X.shape[1] > 0


def test_preprocess_dataframe_encodes_target(raw_churn_df):
    _, y = preprocess_dataframe(raw_churn_df, target_col="Churn")
    assert set(y.unique()).issubset({0, 1})
    assert y.dtype in (int, "int64", "int32")
    assert (y == 1).sum() > 0
    assert (y == 0).sum() > 0


def test_preprocess_single_input_creates_dataframe():
    inp = PredictionInput()
    result = preprocess_single_input(inp)
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 1
    expected_cols = {
        "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
        "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
        "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
        "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
        "MonthlyCharges", "TotalCharges",
    }
    assert expected_cols == set(result.columns)


def test_get_feature_names_returns_list():
    names = get_feature_names()
    assert isinstance(names, list)
    assert len(names) > 0
    assert all(isinstance(n, str) for n in names)
