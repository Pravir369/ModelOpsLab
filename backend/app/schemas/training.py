from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class TrainingRequest(BaseModel):
    dataset_version_id: UUID
    model_type: str = "xgboost"
    hyperparameters: dict = {}
    notes: str | None = None


class TrainingRunResponse(BaseModel):
    id: UUID
    dataset_version_id: UUID
    mlflow_run_id: str | None = None
    status: str
    model_type: str
    hyperparameters: dict
    metrics: dict
    feature_importance: dict | None = None
    training_duration_seconds: float | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class TrainingRunListItem(BaseModel):
    id: UUID
    dataset_version_id: UUID
    status: str
    model_type: str
    metrics: dict
    training_duration_seconds: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
