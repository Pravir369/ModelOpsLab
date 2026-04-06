import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.model_registry import RegisteredModel
from app.models.training_run import TrainingRun


def register_model(
    db: Session,
    training_run_id: uuid.UUID,
    name: str,
    stage: str,
    promoted_by: str | None = None,
    promotion_reason: str | None = None,
) -> RegisteredModel:
    run = db.query(TrainingRun).filter(TrainingRun.id == training_run_id).first()
    if not run:
        raise ValueError(f"Training run {training_run_id} not found")
    if run.status != "completed":
        raise ValueError(f"Training run {training_run_id} is not completed (status={run.status})")

    max_version = (
        db.query(RegisteredModel.version)
        .filter(RegisteredModel.name == name)
        .order_by(RegisteredModel.version.desc())
        .first()
    )
    next_version = (max_version[0] + 1) if max_version else 1

    model = RegisteredModel(
        training_run_id=training_run_id,
        name=name,
        version=next_version,
        stage=stage,
        artifact_path=run.artifact_path or "",
        metrics_snapshot=run.metrics or {},
        promoted_by=promoted_by,
        promotion_reason=promotion_reason,
        feature_columns=list(run.feature_importance.keys()) if run.feature_importance else None,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


def list_models(
    db: Session,
    stage: str | None = None,
    name: str | None = None,
) -> list[RegisteredModel]:
    query = db.query(RegisteredModel)
    if stage:
        query = query.filter(RegisteredModel.stage == stage)
    if name:
        query = query.filter(RegisteredModel.name == name)
    return query.order_by(RegisteredModel.created_at.desc()).all()


def get_model(db: Session, model_id: uuid.UUID) -> RegisteredModel | None:
    return db.query(RegisteredModel).filter(RegisteredModel.id == model_id).first()


def get_production_model(db: Session, model_name: str) -> RegisteredModel | None:
    return (
        db.query(RegisteredModel)
        .filter(RegisteredModel.name == model_name, RegisteredModel.stage == "production")
        .first()
    )


DEFAULT_SERVING_MODEL_NAME = "churn-model"


def resolve_serving_production_model(db: Session) -> RegisteredModel | None:
    """Model used for /predict and monitoring when no explicit registry name is given.

    Prefers ``churn-model`` in production; otherwise the most recently promoted
    production model (any name).
    """
    preferred = get_production_model(db, DEFAULT_SERVING_MODEL_NAME)
    if preferred:
        return preferred
    candidates = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.stage == "production")
        .all()
    )
    if not candidates:
        return None

    def _sort_key(reg: RegisteredModel) -> tuple[float, int]:
        t = reg.promoted_at or reg.created_at
        if t is None:
            return (0.0, reg.version)
        return (t.timestamp(), reg.version)

    return max(candidates, key=_sort_key)


def transition_stage(
    db: Session,
    model_id: uuid.UUID,
    new_stage: str,
    promoted_by: str | None = None,
    reason: str | None = None,
) -> RegisteredModel:
    model = db.query(RegisteredModel).filter(RegisteredModel.id == model_id).first()
    if not model:
        raise ValueError(f"Model {model_id} not found")

    if new_stage == "production":
        current_prod = (
            db.query(RegisteredModel)
            .filter(
                RegisteredModel.name == model.name,
                RegisteredModel.stage == "production",
                RegisteredModel.id != model_id,
            )
            .first()
        )
        if current_prod:
            current_prod.stage = "archived"

    model.stage = new_stage
    model.promoted_at = datetime.now(timezone.utc)
    if promoted_by:
        model.promoted_by = promoted_by
    if reason:
        model.promotion_reason = reason

    db.commit()
    db.refresh(model)
    return model


def rollback_model(db: Session, model_name: str) -> tuple[RegisteredModel, RegisteredModel]:
    current_prod = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.name == model_name, RegisteredModel.stage == "production")
        .first()
    )

    last_archived = (
        db.query(RegisteredModel)
        .filter(RegisteredModel.name == model_name, RegisteredModel.stage == "archived")
        .order_by(RegisteredModel.promoted_at.desc())
        .first()
    )
    if not last_archived:
        raise ValueError(f"No archived model found for '{model_name}' to rollback to")

    if current_prod:
        current_prod.stage = "archived"

    last_archived.stage = "production"
    last_archived.promoted_at = datetime.now(timezone.utc)

    db.commit()
    if current_prod:
        db.refresh(current_prod)
    db.refresh(last_archived)
    return current_prod, last_archived
