import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.registry import (
    PromoteRequest,
    RegisteredModelResponse,
    RollbackResponse,
    StageTransitionRequest,
)
from app.services import registry_service

router = APIRouter()


@router.post("/register", response_model=RegisteredModelResponse, status_code=status.HTTP_201_CREATED)
def register_model(request: PromoteRequest, db: Session = Depends(get_db)):
    try:
        model = registry_service.register_model(
            db=db,
            training_run_id=request.training_run_id,
            name=request.name,
            stage=request.stage,
            promoted_by=request.promoted_by,
            promotion_reason=request.promotion_reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return model


@router.get("/", response_model=list[RegisteredModelResponse])
def list_models(
    stage: str | None = Query(None),
    name: str | None = Query(None),
    db: Session = Depends(get_db),
):
    return registry_service.list_models(db, stage=stage, name=name)


@router.get("/production/{model_name}", response_model=RegisteredModelResponse)
def get_production_model(model_name: str, db: Session = Depends(get_db)):
    model = registry_service.get_production_model(db, model_name)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No production model found for '{model_name}'",
        )
    return model


@router.get("/{model_id}", response_model=RegisteredModelResponse)
def get_model(model_id: uuid.UUID, db: Session = Depends(get_db)):
    model = registry_service.get_model(db, model_id)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")
    return model


@router.put("/{model_id}/stage", response_model=RegisteredModelResponse)
def transition_stage(
    model_id: uuid.UUID,
    request: StageTransitionRequest,
    db: Session = Depends(get_db),
):
    try:
        model = registry_service.transition_stage(
            db=db,
            model_id=model_id,
            new_stage=request.stage,
            promoted_by=request.promoted_by,
            reason=request.reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return model


@router.post("/rollback/{model_name}", response_model=RollbackResponse)
def rollback_model(model_name: str, db: Session = Depends(get_db)):
    try:
        archived_model, restored_model = registry_service.rollback_model(db, model_name)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return RollbackResponse(
        rolled_back_model_id=archived_model.id if archived_model else restored_model.id,
        restored_model_id=restored_model.id,
        new_production_stage="production",
        message=f"Rolled back to model version {restored_model.version}",
    )
