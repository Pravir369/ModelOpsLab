from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DatasetUploadResponse(BaseModel):
    id: UUID
    name: str
    version: int
    file_hash: str
    row_count: int
    column_count: int
    schema_info: dict
    column_stats: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetListItem(BaseModel):
    id: UUID
    name: str
    version: int
    row_count: int
    column_count: int
    file_hash: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetDetail(DatasetUploadResponse):
    target_column: str
    train_split_hash: str | None = None
    test_split_hash: str | None = None
    description: str | None = None
