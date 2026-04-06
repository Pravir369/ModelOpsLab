import io

import pandas as pd
import pytest
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from app.ml.evaluator import evaluate_model
from app.ml.preprocessing import build_preprocessing_pipeline

EXPECTED_KEYS = {"roc_auc", "accuracy", "precision", "recall", "f1",
                 "confusion_matrix", "pr_auc"}


@pytest.fixture()
def _fitted_pipeline_and_split(sample_csv_bytes):
    df = pd.read_csv(io.BytesIO(sample_csv_bytes))
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)

    y = df["Churn"].map({"Yes": 1, "No": 0}).astype(int)
    X = df.drop(columns=["customerID", "Churn"], errors="ignore")

    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, stratify=y, random_state=42
    )

    preprocessor = build_preprocessing_pipeline(
        pd.concat([X_train, pd.DataFrame(y_train, columns=["Churn"])], axis=1)
    )
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", XGBClassifier(
            n_estimators=10, max_depth=3, use_label_encoder=False,
            eval_metric="logloss", random_state=42,
        )),
    ])
    pipeline.fit(X_train, y_train)
    return pipeline, X_test, y_test


class TestEvaluateModel:
    def test_returns_all_metrics(self, _fitted_pipeline_and_split):
        pipeline, X_test, y_test = _fitted_pipeline_and_split
        metrics = evaluate_model(pipeline, X_test, y_test)
        assert EXPECTED_KEYS == set(metrics.keys())

    def test_values_in_range(self, _fitted_pipeline_and_split):
        pipeline, X_test, y_test = _fitted_pipeline_and_split
        metrics = evaluate_model(pipeline, X_test, y_test)
        for key in ("roc_auc", "accuracy", "precision", "recall", "f1", "pr_auc"):
            assert 0.0 <= metrics[key] <= 1.0, f"{key} out of range: {metrics[key]}"

    def test_confusion_matrix_shape(self, _fitted_pipeline_and_split):
        pipeline, X_test, y_test = _fitted_pipeline_and_split
        metrics = evaluate_model(pipeline, X_test, y_test)
        cm = metrics["confusion_matrix"]
        assert len(cm) == 2
        assert all(len(row) == 2 for row in cm)
