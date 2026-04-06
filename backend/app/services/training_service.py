import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.dataset import DatasetVersion
from app.models.training_run import TrainingRun


def start_training(
    db: Session,
    dataset_version_id: uuid.UUID,
    model_type: str,
    hyperparameters: dict,
    notes: str | None = None,
) -> TrainingRun:
    dataset_version = (
        db.query(DatasetVersion).filter(DatasetVersion.id == dataset_version_id).first()
    )
    if not dataset_version:
        raise ValueError(f"Dataset version {dataset_version_id} not found")

    run = TrainingRun(
        dataset_version_id=dataset_version_id,
        model_type=model_type,
        hyperparameters=hyperparameters,
        status="running",
        notes=notes,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    try:
        from app.ml.trainer import run_training

        result = run_training(
            dataset_version=dataset_version,
            hyperparameters=hyperparameters,
            model_type=model_type,
        )

        run.metrics = result.get("metrics", {})
        run.feature_importance = result.get("feature_importance")
        run.artifact_path = result.get("artifact_path")
        run.mlflow_run_id = result.get("mlflow_run_id")
        run.mlflow_experiment_id = result.get("mlflow_experiment_id")
        run.training_duration_seconds = result.get("training_duration_seconds")
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)

    except Exception as exc:
        run.status = "failed"
        run.notes = (run.notes or "") + f"\nError: {exc}"

    db.commit()
    db.refresh(run)
    return run


def list_training_runs(
    db: Session,
    dataset_version_id: uuid.UUID | None = None,
    status: str | None = None,
) -> list[TrainingRun]:
    query = db.query(TrainingRun)
    if dataset_version_id:
        query = query.filter(TrainingRun.dataset_version_id == dataset_version_id)
    if status:
        query = query.filter(TrainingRun.status == status)
    return query.order_by(TrainingRun.created_at.desc()).all()


def get_training_run(db: Session, run_id: uuid.UUID) -> TrainingRun | None:
    return db.query(TrainingRun).filter(TrainingRun.id == run_id).first()
