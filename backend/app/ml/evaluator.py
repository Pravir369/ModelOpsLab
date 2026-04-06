import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
)

from app.ml.pipeline_predict import pipeline_predict_proba


def evaluate_model(pipeline, X_test: np.ndarray, y_test: np.ndarray) -> dict:
    X_df = X_test if isinstance(X_test, pd.DataFrame) else pd.DataFrame(X_test)
    y_pred, proba_full = pipeline_predict_proba(pipeline, X_df)
    y_proba = proba_full[:, 1]

    report = classification_report(y_test, y_pred, output_dict=True)
    churn_metrics = report["1"]

    precision_arr, recall_arr, _ = precision_recall_curve(y_test, y_proba)
    pr_auc = float(np.trapz(precision_arr[::-1], recall_arr[::-1]))

    cm = confusion_matrix(y_test, y_pred).tolist()

    return {
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(churn_metrics["precision"]), 4),
        "recall": round(float(churn_metrics["recall"]), 4),
        "f1": round(float(churn_metrics["f1-score"]), 4),
        "confusion_matrix": cm,
        "pr_auc": round(float(pr_auc), 4),
    }
