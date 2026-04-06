import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.dataset import DatasetDetail, DatasetListItem, DatasetUploadResponse
from app.services import dataset_service

router = APIRouter()


@router.post("/", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Query(None),
    description: str | None = Query(None),
    target_column: str = Query("Churn"),
    db: Session = Depends(get_db),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Uploaded file is empty")

    dataset_version = dataset_service.save_and_register_dataset(
        db=db,
        file_content=content,
        original_filename=file.filename or "unknown.csv",
        name=name,
        description=description,
        target_column=target_column,
    )
    return dataset_version


@router.get("/", response_model=list[DatasetListItem])
def list_datasets(
    name: str | None = Query(None),
    db: Session = Depends(get_db),
):
    return dataset_service.list_datasets(db, name=name)


@router.get("/{dataset_id}", response_model=DatasetDetail)
def get_dataset(dataset_id: uuid.UUID, db: Session = Depends(get_db)):
    dataset = dataset_service.get_dataset(db, dataset_id)
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
    return dataset


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: uuid.UUID, db: Session = Depends(get_db)):
    deleted = dataset_service.delete_dataset(db, dataset_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
