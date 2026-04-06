"""Inference helpers that avoid sklearn 1.6 + XGBoost Pipeline.predict fitted-check bugs."""

from __future__ import annotations

import numpy as np
import pandas as pd


def pipeline_predict_proba(pipeline, X: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Return (y_pred, full predict_proba matrix)."""
    if (
        hasattr(pipeline, "named_steps")
        and "preprocessor" in pipeline.named_steps
        and "classifier" in pipeline.named_steps
    ):
        Xt = pipeline.named_steps["preprocessor"].transform(X)
        clf = pipeline.named_steps["classifier"]
        y_pred = clf.predict(Xt)
        proba = clf.predict_proba(Xt)
        return y_pred, proba
    y_pred = pipeline.predict(X)
    proba = pipeline.predict_proba(X)
    return y_pred, proba
