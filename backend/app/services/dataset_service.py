import hashlib
import os
import uuid

import pandas as pd
from sqlalchemy.orm import Session

from app.config import resolve_dataset_file_path, settings
from app.models.dataset import DatasetVersion

UPLOAD_DIR = settings.UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _compute_column_stats(df: pd.DataFrame) -> dict:
    stats = {}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            stats[col] = {
                "mean": round(float(df[col].mean()), 4) if not df[col].isna().all() else None,
                "std": round(float(df[col].std()), 4) if not df[col].isna().all() else None,
                "min": float(df[col].min()) if not df[col].isna().all() else None,
                "max": float(df[col].max()) if not df[col].isna().all() else None,
                "nulls": int(df[col].isna().sum()),
            }
        else:
            value_counts = df[col].value_counts()
            stats[col] = {
                "unique_count": int(df[col].nunique()),
                "top_values": {str(k): int(v) for k, v in value_counts.head(10).items()},
            }
    return stats


def save_and_register_dataset(
    db: Session,
    file_content: bytes,
    original_filename: str,
    name: str | None = None,
    description: str | None = None,
    target_column: str = "Churn",
) -> DatasetVersion:
    dataset_name = name or os.path.splitext(original_filename)[0]

    file_hash = hashlib.sha256(file_content).hexdigest()

    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}.csv")
    with open(file_path, "wb") as f:
        f.write(file_content)

    df = pd.read_csv(file_path)
    row_count = len(df)
    column_count = len(df.columns)
    schema_info = {col: str(dtype) for col, dtype in df.dtypes.items()}
    column_stats = _compute_column_stats(df)

    max_version = (
        db.query(DatasetVersion.version)
        .filter(DatasetVersion.name == dataset_name)
        .order_by(DatasetVersion.version.desc())
        .first()
    )
    next_version = (max_version[0] + 1) if max_version else 1

    dataset_version = DatasetVersion(
        name=dataset_name,
        version=next_version,
        file_hash=file_hash,
        file_path=file_path,
        row_count=row_count,
        column_count=column_count,
        schema_info=schema_info,
        column_stats=column_stats,
        target_column=target_column,
        description=description,
    )
    db.add(dataset_version)
    db.commit()
    db.refresh(dataset_version)
    return dataset_version


def list_datasets(db: Session, name: str | None = None) -> list[DatasetVersion]:
    query = db.query(DatasetVersion)
    if name:
        query = query.filter(DatasetVersion.name == name)
    return query.order_by(DatasetVersion.created_at.desc()).all()


def get_dataset(db: Session, dataset_id: uuid.UUID) -> DatasetVersion | None:
    return db.query(DatasetVersion).filter(DatasetVersion.id == dataset_id).first()


def delete_dataset(db: Session, dataset_id: uuid.UUID) -> bool:
    dataset = db.query(DatasetVersion).filter(DatasetVersion.id == dataset_id).first()
    if not dataset:
        return False
    path = resolve_dataset_file_path(dataset.file_path)
    if os.path.exists(path):
        os.remove(path)
    db.delete(dataset)
    db.commit()
    return True
