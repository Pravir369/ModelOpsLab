import io

import pandas as pd
import pytest
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from app.ml.evaluator import evaluate_model
from app.ml.preprocessing import build_preprocessing_pipeline, preprocess_dataframe


@pytest.fixture()
def _trained_pipeline(sample_csv_bytes):
    """Train a small pipeline and return (pipeline, X_test, y_test)."""
    df = pd.read_csv(io.BytesIO(sample_csv_bytes))
    _, y = preprocess_dataframe(df)

    X_raw = df.drop(columns=["customerID", "Churn"], errors="ignore").copy()
    X_raw["TotalCharges"] = pd.to_numeric(X_raw["TotalCharges"], errors="coerce").fillna(0.0)

    preprocessor = build_preprocessing_pipeline(df)
    pipeline = Pipeline(
        [
            ("preprocessor", preprocessor),
            (
                "classifier",
                XGBClassifier(
                    n_estimators=10,
                    max_depth=3,
                    random_state=42,
                    eval_metric="logloss",
                    use_label_encoder=False,
                ),
            ),
        ]
    )
    pipeline.fit(X_raw, y)
    return pipeline, X_raw, y


def test_evaluate_model_returns_all_metrics(_trained_pipeline):
    pipeline, X_test, y_test = _trained_pipeline
    metrics = evaluate_model(pipeline, X_test, y_test)
    expected_keys = {"roc_auc", "accuracy", "precision", "recall", "f1", "confusion_matrix", "pr_auc"}
    assert expected_keys == set(metrics.keys())


def test_evaluate_model_values_in_range(_trained_pipeline):
    pipeline, X_test, y_test = _trained_pipeline
    metrics = evaluate_model(pipeline, X_test, y_test)
    for key in ("roc_auc", "accuracy", "precision", "recall", "f1", "pr_auc"):
        assert 0.0 <= metrics[key] <= 1.0, f"{key}={metrics[key]} out of [0, 1]"


def test_confusion_matrix_shape(_trained_pipeline):
    pipeline, X_test, y_test = _trained_pipeline
    cm = evaluate_model(pipeline, X_test, y_test)["confusion_matrix"]
    assert len(cm) == 2
    assert all(len(row) == 2 for row in cm)
