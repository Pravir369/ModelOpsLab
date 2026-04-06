import pandas as pd
import pytest

from app.ml.preprocessing import (
    _clean_total_charges,
    get_feature_names,
    preprocess_dataframe,
    preprocess_single_input,
)
from app.schemas.prediction import PredictionInput


class TestCleanTotalCharges:
    def test_handles_spaces(self):
        df = pd.DataFrame({"TotalCharges": [" ", "  ", "100.5", ""]})
        result = _clean_total_charges(df)
        assert result["TotalCharges"].iloc[0] == 0.0
        assert result["TotalCharges"].iloc[1] == 0.0
        assert result["TotalCharges"].iloc[2] == 100.5
        assert result["TotalCharges"].iloc[3] == 0.0


class TestPreprocessDataframe:
    def test_returns_correct_shapes(self, sample_df):
        X, y = preprocess_dataframe(sample_df)
        assert len(X) == 50
        assert len(y) == 50
        assert X.shape[0] == y.shape[0]

    def test_encodes_target_as_binary(self, sample_df):
        _, y = preprocess_dataframe(sample_df)
        assert set(y.unique()).issubset({0, 1})
        assert y.dtype in ("int64", "int32", "int")

    def test_drops_customer_id(self, sample_df):
        X, _ = preprocess_dataframe(sample_df)
        assert "customerID" not in X.columns


class TestPreprocessSingleInput:
    def test_creates_dataframe(self):
        inp = PredictionInput()
        df = preprocess_single_input(inp)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        expected_cols = {"gender", "SeniorCitizen", "Partner", "Dependents",
                         "tenure", "MonthlyCharges", "TotalCharges"}
        assert expected_cols.issubset(set(df.columns))


class TestGetFeatureNames:
    def test_returns_non_empty_list_of_strings(self):
        names = get_feature_names()
        assert isinstance(names, list)
        assert len(names) > 0
        assert all(isinstance(n, str) for n in names)
