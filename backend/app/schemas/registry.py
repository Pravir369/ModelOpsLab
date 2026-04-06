from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class PromoteRequest(BaseModel):
    training_run_id: UUID
    name: str = "churn-model"
    stage: str = "staging"
    promoted_by: str = "admin"
    promotion_reason: str | None = None


class RegisteredModelResponse(BaseModel):
    id: UUID
    training_run_id: UUID
    name: str
    version: int
    stage: str
    metrics_snapshot: dict
    promoted_by: str | None = None
    promotion_reason: str | None = None
    created_at: datetime
    promoted_at: datetime | None = None

    model_config = {"from_attributes": True}


class StageTransitionRequest(BaseModel):
    stage: str  # development | staging | production | archived
    promoted_by: str = "admin"
    reason: str | None = None


class RollbackResponse(BaseModel):
    rolled_back_model_id: UUID
    restored_model_id: UUID
    new_production_stage: str
    message: str
