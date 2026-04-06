import time

import joblib
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.ml.pipeline_predict import pipeline_predict_proba
from app.models.model_registry import RegisteredModel
from app.models.prediction_log import PredictionLog
from app.schemas.prediction import (
    BatchPredictionInput,
    BatchPredictionResponse,
    PredictionInput,
    PredictionResponse,
)

router = APIRouter()

_model_cache: dict[str, object] = {}


def _get_production_model(db: Session) -> RegisteredModel:
    model = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.name == "churn-model", RegisteredModel.stage == "production")
        .first()
    )
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No production model found for 'churn-model'",
        )
    return model


def _load_model(artifact_path: str):
    if artifact_path not in _model_cache:
        _model_cache[artifact_path] = joblib.load(artifact_path)
    return _model_cache[artifact_path]


def _predict_single(
    db: Session,
    input_data: PredictionInput,
    registered_model: RegisteredModel,
    sklearn_model: object,
) -> PredictionResponse:
    from app.ml.preprocessing import preprocess_single_input

    start = time.perf_counter()

    df = preprocess_single_input(input_data)
    y_pred, proba = pipeline_predict_proba(sklearn_model, df)
    prediction = int(y_pred[0])
    probability = float(proba[0][1])

    latency_ms = (time.perf_counter() - start) * 1000

    log = PredictionLog(
        model_id=registered_model.id,
        model_version=registered_model.version,
        input_data=input_data.model_dump(),
        prediction=float(prediction),
        probability=probability,
        latency_ms=latency_ms,
        status="success",
    )
    db.add(log)
    db.commit()

    return PredictionResponse(
        prediction=prediction,
        churn_probability=round(probability, 4),
        model_name=registered_model.name,
        model_version=registered_model.version,
        latency_ms=round(latency_ms, 2),
    )


@router.post("/", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
def predict(input_data: PredictionInput, db: Session = Depends(get_db)):
    registered_model = _get_production_model(db)
    sklearn_model = _load_model(registered_model.artifact_path)
    return _predict_single(db, input_data, registered_model, sklearn_model)


@router.post("/batch", response_model=BatchPredictionResponse, status_code=status.HTTP_201_CREATED)
def predict_batch(batch: BatchPredictionInput, db: Session = Depends(get_db)):
    registered_model = _get_production_model(db)
    sklearn_model = _load_model(registered_model.artifact_path)

    predictions = [
        _predict_single(db, record, registered_model, sklearn_model)
        for record in batch.records
    ]

    return BatchPredictionResponse(
        predictions=predictions,
        total_records=len(predictions),
        model_name=registered_model.name,
        model_version=registered_model.version,
    )
