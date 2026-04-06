import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.dataset import DatasetDetail, DatasetListItem, DatasetUploadResponse
from app.services import dataset_service

router = APIRouter()

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_TELCO_CSV = _BACKEND_ROOT / "sample_data" / "Telco-Customer-Churn.csv"


@router.post("/load-sample", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
def load_sample_telco_dataset(
    db: Session = Depends(get_db),
    target_column: str = Query("Churn"),
):
    """Register the bundled IBM Telco Customer Churn CSV (same bytes as upload)."""
    if not SAMPLE_TELCO_CSV.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bundled sample CSV is missing from the server image.",
        )
    content = SAMPLE_TELCO_CSV.read_bytes()
    return dataset_service.save_and_register_dataset(
        db=db,
        file_content=content,
        original_filename="Telco-Customer-Churn.csv",
        name="telco-churn",
        description=(
            "IBM Telco Customer Churn sample "
            "(https://github.com/IBM/telco-customer-churn-on-icp4d)."
        ),
        target_column=target_column,
    )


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
