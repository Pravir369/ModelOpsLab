"""Tests for app.ml.evaluator."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.evaluator import evaluate_model

EXPECTED_KEYS = {"roc_auc", "accuracy", "precision", "recall", "f1",
                 "confusion_matrix", "pr_auc"}


def _make_trained_pipeline():
    rng = np.random.RandomState(42)
    X = rng.randn(200, 5)
    y = (X[:, 0] + 0.5 * X[:, 1] > 0).astype(int)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(random_state=42)),
    ])
    pipeline.fit(X, y)
    return pipeline, X, y


def test_evaluate_model_returns_all_metrics():
    pipeline, X, y = _make_trained_pipeline()
    metrics = evaluate_model(pipeline, X, y)
    assert EXPECTED_KEYS == set(metrics.keys())


def test_evaluate_model_values_in_range():
    pipeline, X, y = _make_trained_pipeline()
    metrics = evaluate_model(pipeline, X, y)

    for key in ("roc_auc", "accuracy", "precision", "recall", "f1", "pr_auc"):
        assert 0.0 <= metrics[key] <= 1.0, f"{key} out of range: {metrics[key]}"


def test_confusion_matrix_shape():
    pipeline, X, y = _make_trained_pipeline()
    metrics = evaluate_model(pipeline, X, y)

    cm = metrics["confusion_matrix"]
    assert isinstance(cm, list)
    assert len(cm) == 2
    assert all(len(row) == 2 for row in cm)
