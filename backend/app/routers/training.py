import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.training import SearchResult, TrainingRequest, TrainingRunListItem, TrainingRunResponse
from app.services import training_service

router = APIRouter()


@router.post("/", response_model=TrainingRunResponse, status_code=status.HTTP_201_CREATED)
def create_training_run(request: TrainingRequest, db: Session = Depends(get_db)):
    try:
        run = training_service.start_training(
            db=db,
            dataset_version_id=request.dataset_version_id,
            model_type=request.model_type,
            hyperparameters=request.hyperparameters,
            notes=request.notes,
            search_type=request.search_type,
            search_space=request.search_space,
            search_iterations=request.search_iterations,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return run


@router.post("/search", response_model=SearchResult, status_code=status.HTTP_200_OK)
def search_hyperparameters(request: TrainingRequest, db: Session = Depends(get_db)):
    if not request.search_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="search_type must be 'grid' or 'random'",
        )
    try:
        result = training_service.start_search(
            db=db,
            dataset_version_id=request.dataset_version_id,
            model_type=request.model_type,
            hyperparameters=request.hyperparameters,
            search_type=request.search_type,
            search_space=request.search_space,
            search_iterations=request.search_iterations,
            notes=request.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return result


@router.get("/", response_model=list[TrainingRunListItem])
def list_training_runs(
    dataset_version_id: uuid.UUID | None = Query(None),
    run_status: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    return training_service.list_training_runs(
        db, dataset_version_id=dataset_version_id, status=run_status
    )


@router.get("/{run_id}", response_model=TrainingRunResponse)
def get_training_run(run_id: uuid.UUID, db: Session = Depends(get_db)):
    run = training_service.get_training_run(db, run_id)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Training run not found")
    return run


@router.get("/{run_id}/compare", response_model=dict)
def compare_training_runs(
    run_id: uuid.UUID,
    compare_with: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
):
    run_a = training_service.get_training_run(db, run_id)
    run_b = training_service.get_training_run(db, compare_with)

    if not run_a:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Training run {run_id} not found")
    if not run_b:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Training run {compare_with} not found")

    schema = TrainingRunResponse.model_validate(run_a)
    schema_b = TrainingRunResponse.model_validate(run_b)

    return {
        "run_a": schema.model_dump(mode="json"),
        "run_b": schema_b.model_dump(mode="json"),
    }
