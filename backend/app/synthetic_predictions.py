import logging
import random
from datetime import datetime, timedelta, timezone

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.ml.pipeline_predict import pipeline_predict_proba
from app.models.model_registry import RegisteredModel
from app.models.prediction_log import PredictionLog

logger = logging.getLogger(__name__)

CATEGORICAL_VALUES = {
    "gender": ["Female", "Male"],
    "SeniorCitizen": [0, 1],
    "Partner": ["Yes", "No"],
    "Dependents": ["Yes", "No"],
    "PhoneService": ["Yes", "No"],
    "MultipleLines": ["Yes", "No", "No phone service"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "OnlineSecurity": ["Yes", "No", "No internet service"],
    "OnlineBackup": ["Yes", "No", "No internet service"],
    "DeviceProtection": ["Yes", "No", "No internet service"],
    "TechSupport": ["Yes", "No", "No internet service"],
    "StreamingTV": ["Yes", "No", "No internet service"],
    "StreamingMovies": ["Yes", "No", "No internet service"],
    "Contract": ["Month-to-month", "One year", "Two year"],
    "PaperlessBilling": ["Yes", "No"],
    "PaymentMethod": [
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ],
}


def _random_customer_row() -> dict:
    tenure = random.randint(1, 72)
    monthly = round(random.uniform(20.0, 120.0), 2)
    total = round(tenure * monthly * random.uniform(0.5, 1.5), 2)

    row = {
        "tenure": tenure,
        "MonthlyCharges": monthly,
        "TotalCharges": total,
    }
    for col, choices in CATEGORICAL_VALUES.items():
        row[col] = random.choice(choices)
    return row


def generate_synthetic_predictions(db: Session, count: int = 200) -> None:
    prod_model = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.name == "churn-model", RegisteredModel.stage == "production")
        .first()
    )
    if not prod_model:
        logger.info("No production model found — skipping synthetic predictions")
        return

    pipeline = joblib.load(prod_model.artifact_path)
    now = datetime.now(timezone.utc)
    logs = []

    for _ in range(count):
        row = _random_customer_row()
        input_df = pd.DataFrame([row])

        _, proba_full = pipeline_predict_proba(pipeline, input_df)
        proba = proba_full[0]
        prediction = int(np.argmax(proba))
        probability = float(proba[1])

        latency = round(random.uniform(1.5, 15.0), 2)
        created_at = now - timedelta(hours=random.uniform(0, 24))

        logs.append(PredictionLog(
            model_id=prod_model.id,
            model_version=prod_model.version,
            input_data=row,
            prediction=float(prediction),
            probability=probability,
            latency_ms=latency,
            status="success",
            created_at=created_at,
        ))

    db.add_all(logs)
    db.commit()
    logger.info("Generated %d synthetic predictions", count)
