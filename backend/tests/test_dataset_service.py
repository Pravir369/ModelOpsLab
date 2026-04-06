"""Tests for app.services.dataset_service."""

import uuid

from app.models.dataset import DatasetVersion
from app.services.dataset_service import (
    delete_dataset,
    list_datasets,
    save_and_register_dataset,
)


def test_save_and_register_dataset(db_session, sample_csv_bytes, upload_dir):
    dv = save_and_register_dataset(
        db=db_session,
        file_content=sample_csv_bytes,
        original_filename="test_churn.csv",
    )
    assert isinstance(dv, DatasetVersion)
    assert dv.row_count == 20
    assert dv.column_count == 21
    assert isinstance(dv.file_hash, str) and len(dv.file_hash) == 64


def test_list_datasets_returns_all(db_session, sample_csv_bytes, upload_dir):
    save_and_register_dataset(db=db_session, file_content=sample_csv_bytes,
                              original_filename="a.csv", name="ds-a")
    save_and_register_dataset(db=db_session, file_content=sample_csv_bytes,
                              original_filename="b.csv", name="ds-b")
    datasets = list_datasets(db_session)
    assert len(datasets) == 2


def test_delete_dataset_removes_record(db_session, sample_csv_bytes, upload_dir):
    dv = save_and_register_dataset(
        db=db_session,
        file_content=sample_csv_bytes,
        original_filename="delete_me.csv",
    )
    assert delete_dataset(db_session, dv.id) is True
    remaining = list_datasets(db_session)
    assert len(remaining) == 0
    assert delete_dataset(db_session, uuid.uuid4()) is False
