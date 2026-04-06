import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.models.dataset import DatasetVersion
from app.models.training_run import TrainingRun


def start_training(
    db: Session,
    dataset_version_id: uuid.UUID,
    model_type: str,
    hyperparameters: dict,
    notes: str | None = None,
    search_type: str | None = None,
    search_space: dict | None = None,
    search_iterations: int = 10,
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
        if search_type and search_space:
            from app.ml.trainer import run_training_with_search

            result = run_training_with_search(
                dataset_version=dataset_version,
                search_type=search_type,
                search_space=search_space,
                search_iterations=search_iterations,
                model_type=model_type,
            )
            search_info = (
                f"\nSearch type: {search_type}"
                f"\nBest params: {result.get('best_params')}"
                f"\nTop results: {result.get('search_results')}"
            )
            run.notes = (run.notes or "") + search_info
            run.hyperparameters = result.get("best_params", hyperparameters)
        else:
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
        logger.exception("Training run %s failed", run.id)
        run.status = "failed"
        run.notes = (run.notes or "") + f"\nError: {exc}"

    db.commit()
    db.refresh(run)
    return run


def start_search(
    db: Session,
    dataset_version_id: uuid.UUID,
    model_type: str,
    hyperparameters: dict,
    search_type: str,
    search_space: dict | None = None,
    search_iterations: int = 5,
    notes: str | None = None,
) -> dict:
    """Run hyperparameter search, creating a TrainingRun for each combination."""
    dataset_version = (
        db.query(DatasetVersion).filter(DatasetVersion.id == dataset_version_id).first()
    )
    if not dataset_version:
        raise ValueError(f"Dataset version {dataset_version_id} not found")

    from app.ml.search import run_hyperparameter_search

    results = run_hyperparameter_search(
        dataset_version=dataset_version,
        search_type=search_type,
        search_space=search_space,
        search_iterations=search_iterations,
        base_hyperparameters=hyperparameters,
    )

    runs: list[TrainingRun] = []
    for result in results:
        run = TrainingRun(
            dataset_version_id=dataset_version_id,
            model_type=model_type,
            hyperparameters=result.get("hyperparameters", {}),
            metrics=result.get("metrics", {}),
            feature_importance=result.get("feature_importance"),
            artifact_path=result.get("artifact_path"),
            mlflow_run_id=result.get("mlflow_run_id"),
            mlflow_experiment_id=result.get("mlflow_experiment_id"),
            training_duration_seconds=result.get("training_duration_seconds"),
            status="completed",
            completed_at=datetime.now(timezone.utc),
            notes=notes,
        )
        db.add(run)
        runs.append(run)

    db.commit()
    for run in runs:
        db.refresh(run)

    best_run = max(runs, key=lambda r: r.metrics.get("roc_auc", 0))

    return {
        "best_run_id": best_run.id,
        "best_metrics": best_run.metrics,
        "best_hyperparameters": best_run.hyperparameters,
        "total_runs": len(runs),
        "all_runs": runs,
    }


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
