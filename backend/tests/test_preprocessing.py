import io

import pandas as pd
import pytest

from app.ml.preprocessing import (
    _clean_total_charges,
    get_feature_names,
    preprocess_dataframe,
    preprocess_single_input,
)
from app.schemas.prediction import PredictionInput


def test_clean_total_charges_handles_spaces():
    df = pd.DataFrame({"TotalCharges": [" ", "100.5", " ", "200"]})
    result = _clean_total_charges(df)
    assert result["TotalCharges"].tolist() == [0.0, 100.5, 0.0, 200.0]


def test_preprocess_dataframe_returns_correct_shapes(sample_csv_bytes):
    df = pd.read_csv(io.BytesIO(sample_csv_bytes))
    X, y = preprocess_dataframe(df)
    assert len(X) == 50
    assert len(y) == 50
    assert X.shape[1] > 0


def test_preprocess_dataframe_encodes_target(sample_csv_bytes):
    df = pd.read_csv(io.BytesIO(sample_csv_bytes))
    _, y = preprocess_dataframe(df)
    assert set(y.unique()).issubset({0, 1})
    assert y.dtype in ("int64", "int32")


def test_preprocess_single_input_creates_dataframe():
    inp = PredictionInput()
    df = preprocess_single_input(inp)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 1
    assert "tenure" in df.columns
    assert "MonthlyCharges" in df.columns


def test_get_feature_names_returns_list():
    names = get_feature_names()
    assert isinstance(names, list)
    assert len(names) > 0
    assert all(isinstance(n, str) for n in names)
