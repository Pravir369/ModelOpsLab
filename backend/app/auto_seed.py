import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models.dataset import DatasetVersion

logger = logging.getLogger(__name__)

DATASET_URL = (
    "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d"
    "/master/data/Telco-Customer-Churn.csv"
)


def auto_seed_if_empty(db: Session) -> None:
    try:
        existing = db.query(DatasetVersion).first()
        if existing:
            logger.info("Database already contains data — skipping auto-seed")
            return

        logger.info("Empty database detected — starting auto-seed")

        try:
            import httpx
        except ImportError:
            logger.warning("httpx not installed — cannot download seed dataset, skipping auto-seed")
            return

        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        csv_path = upload_dir / "telco_churn_seed.csv"

        if not csv_path.exists():
            logger.info("Downloading Telco Churn dataset...")
            resp = httpx.get(DATASET_URL, follow_redirects=True, timeout=30)
            resp.raise_for_status()
            csv_path.write_bytes(resp.content)
            logger.info("Downloaded %d bytes → %s", len(resp.content), csv_path)
        else:
            logger.info("Seed CSV already exists at %s", csv_path)

        logger.info("Registering dataset...")
        from app.services import dataset_service

        file_content = csv_path.read_bytes()
        dataset_version = dataset_service.save_and_register_dataset(
            db=db,
            file_content=file_content,
            original_filename="telco_churn_seed.csv",
            name="telco-churn",
            description="Telco Customer Churn seed dataset (auto-seeded)",
        )
        logger.info("Dataset registered: id=%s, version=%d", dataset_version.id, dataset_version.version)

        logger.info("Starting training run...")
        from app.services import training_service

        training_run = training_service.start_training(
            db=db,
            dataset_version_id=dataset_version.id,
            model_type="xgboost",
            hyperparameters={},
            notes="Auto-seeded training run",
        )
        logger.info("Training completed: id=%s, status=%s", training_run.id, training_run.status)

        if training_run.status != "completed":
            logger.warning("Training did not complete successfully — skipping model registration")
            return

        logger.info("Registering model...")
        from app.services import registry_service

        model = registry_service.register_model(
            db=db,
            training_run_id=training_run.id,
            name="churn-model",
            stage="staging",
            promoted_by="auto-seed",
            promotion_reason="Initial seed model from Telco Customer Churn dataset",
        )
        logger.info("Model registered: id=%s, version=%d", model.id, model.version)

        logger.info("Promoting model to production...")
        registry_service.transition_stage(
            db=db,
            model_id=model.id,
            new_stage="production",
            promoted_by="auto-seed",
            reason="Auto-promoted on first startup",
        )
        logger.info("Model promoted to production")

        logger.info("Generating synthetic predictions...")
        from app.synthetic_predictions import generate_synthetic_predictions

        generate_synthetic_predictions(db, count=200)

        logger.info("Auto-seed completed successfully")

    except Exception as exc:
        logger.error("Auto-seed failed: %s", exc, exc_info=True)
