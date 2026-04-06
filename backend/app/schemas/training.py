from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class TrainingRequest(BaseModel):
    dataset_version_id: UUID
    model_type: str = "xgboost"
    hyperparameters: dict = {}
    notes: str | None = None
    search_type: str | None = None  # None (single run), "grid", or "random"
    search_space: dict | None = None  # e.g. {"n_estimators": [100, 200, 300], "max_depth": [4, 6, 8]}
    search_iterations: int = 5  # only used for random search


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
    notes: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class TrainingRunListItem(BaseModel):
    id: UUID
    dataset_version_id: UUID
    status: str
    model_type: str
    hyperparameters: dict = {}
    metrics: dict
    training_duration_seconds: float | None = None
    notes: str | None = None
    feature_importance: dict | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SearchResult(BaseModel):
    best_run_id: UUID
    best_metrics: dict
    best_hyperparameters: dict
    total_runs: int
    all_runs: list[TrainingRunListItem]
