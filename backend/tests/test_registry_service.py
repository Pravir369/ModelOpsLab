"""Tests for app.services.registry_service."""

import uuid

from app.models.training_run import TrainingRun
from app.services.registry_service import (
    register_model,
    rollback_model,
    transition_stage,
)


def _make_completed_run(db_session) -> TrainingRun:
    run = TrainingRun(
        dataset_version_id=uuid.uuid4(),
        status="completed",
        model_type="xgboost",
        hyperparameters={},
        metrics={"roc_auc": 0.85},
        feature_importance={"feat_a": 0.4, "feat_b": 0.6},
        artifact_path="/tmp/fake_model.joblib",
    )
    db_session.add(run)
    db_session.commit()
    db_session.refresh(run)
    return run


def test_register_model_creates_version(db_session):
    run = _make_completed_run(db_session)
    model = register_model(
        db=db_session,
        training_run_id=run.id,
        name="test-model",
        stage="staging",
    )
    assert model.version == 1
    assert model.stage == "staging"
    assert model.name == "test-model"


def test_register_model_increments_version(db_session):
    run1 = _make_completed_run(db_session)
    run2 = _make_completed_run(db_session)

    m1 = register_model(db=db_session, training_run_id=run1.id,
                        name="inc-model", stage="staging")
    m2 = register_model(db=db_session, training_run_id=run2.id,
                        name="inc-model", stage="staging")

    assert m1.version == 1
    assert m2.version == 2


def test_transition_to_production_archives_current(db_session):
    run1 = _make_completed_run(db_session)
    run2 = _make_completed_run(db_session)

    m1 = register_model(db=db_session, training_run_id=run1.id,
                        name="prod-model", stage="staging")
    m2 = register_model(db=db_session, training_run_id=run2.id,
                        name="prod-model", stage="staging")

    transition_stage(db=db_session, model_id=m1.id, new_stage="production")
    transition_stage(db=db_session, model_id=m2.id, new_stage="production")

    db_session.refresh(m1)
    db_session.refresh(m2)

    assert m1.stage == "archived"
    assert m2.stage == "production"


def test_rollback_restores_archived(db_session):
    run1 = _make_completed_run(db_session)
    run2 = _make_completed_run(db_session)

    m1 = register_model(db=db_session, training_run_id=run1.id,
                        name="rb-model", stage="staging")
    m2 = register_model(db=db_session, training_run_id=run2.id,
                        name="rb-model", stage="staging")

    transition_stage(db=db_session, model_id=m1.id, new_stage="production")
    transition_stage(db=db_session, model_id=m2.id, new_stage="production")

    rolled_back, restored = rollback_model(db_session, "rb-model")

    db_session.refresh(m1)
    db_session.refresh(m2)

    assert m1.stage == "production"
    assert m2.stage == "archived"
