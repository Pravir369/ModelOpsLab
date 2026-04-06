"""Tests for app.services.training_service."""

import uuid

import pytest

from app.services.training_service import start_training


def test_start_training_completes(db_session, dataset_version, model_dir):
    run = start_training(
        db=db_session,
        dataset_version_id=dataset_version.id,
        model_type="xgboost",
        hyperparameters={},
    )
    assert run.status == "completed"
    assert isinstance(run.metrics, dict)
    assert "roc_auc" in run.metrics
    assert run.artifact_path is not None


def test_start_training_with_missing_dataset_raises(db_session):
    with pytest.raises(ValueError, match="not found"):
        start_training(
            db=db_session,
            dataset_version_id=uuid.uuid4(),
            model_type="xgboost",
            hyperparameters={},
        )
