"""Shared test fixtures for the Model Ops Lab backend.

Patches PostgreSQL-specific column types (JSONB, UUID) so the full ORM model
layer works against an in-memory SQLite database.
"""

from __future__ import annotations

import io
import os
import random
import sys
import uuid
import warnings
from unittest.mock import MagicMock

import joblib
import numpy as np
import pandas as pd
import pytest
from sqlalchemy import JSON, String, TypeDecorator, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning, module="xgboost")

# ---------------------------------------------------------------------------
# 1. Patch PostgreSQL-specific types BEFORE any app model import
# ---------------------------------------------------------------------------

class _SQLiteUUID(TypeDecorator):
    """Store Python uuid.UUID as a 36-char string in SQLite."""

    impl = String
    cache_ok = True

    def __init__(self, as_uuid: bool = False, **kw):
        self.as_uuid = as_uuid
        super().__init__()

    def process_bind_param(self, value, dialect):
        if value is not None:
            return str(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            return uuid.UUID(str(value))
        return value


import sqlalchemy.dialects.postgresql as _pg  # noqa: E402

_pg.JSONB = JSON  # type: ignore[attr-defined]
_pg.UUID = _SQLiteUUID  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# 2. Patch settings to use temp directories
# ---------------------------------------------------------------------------

from app.config import settings  # noqa: E402

_UPLOAD_DIR = os.path.join(os.path.dirname(__file__), ".tmp_uploads")
_MODEL_DIR = os.path.join(os.path.dirname(__file__), ".tmp_models")
settings.UPLOAD_DIR = _UPLOAD_DIR
settings.MODEL_ARTIFACT_DIR = _MODEL_DIR
os.makedirs(_UPLOAD_DIR, exist_ok=True)
os.makedirs(_MODEL_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# 3. Prevent auto_seed from running during startup
# ---------------------------------------------------------------------------

sys.modules["app.auto_seed"] = MagicMock()

# ---------------------------------------------------------------------------
# 4. Import app modules (triggers model registration on Base)
# ---------------------------------------------------------------------------

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

app.router.on_startup.clear()
app.router.on_shutdown.clear()

# ---------------------------------------------------------------------------
# 5. Test database engine (in-memory SQLite, single connection via StaticPool)
# ---------------------------------------------------------------------------

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _clean_tables():
    """Wipe every table and the prediction model cache before each test."""
    from app.routers.predict import _model_cache

    _model_cache.clear()
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    yield


@pytest.fixture()
def db():
    """Yield a fresh SQLAlchemy session, closed after the test."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    """FastAPI TestClient wired to the test database session."""

    def _override():
        yield db

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_csv_bytes() -> bytes:
    """Generate a 50-row synthetic Telco Churn CSV with realistic values.

    Includes two rows where TotalCharges is a space (edge-case for cleaning).
    """
    rng = random.Random(42)
    rows: list[dict] = []
    for i in range(50):
        total = round(rng.uniform(18.0, 8000.0), 2)
        total_str = " " if i in (0, 25) else str(total)
        churn = "Yes" if i < 18 else "No"
        rows.append(
            {
                "customerID": f"CUST-{i:04d}",
                "gender": rng.choice(["Male", "Female"]),
                "SeniorCitizen": rng.choice([0, 1]),
                "Partner": rng.choice(["Yes", "No"]),
                "Dependents": rng.choice(["Yes", "No"]),
                "tenure": rng.randint(0, 72),
                "PhoneService": rng.choice(["Yes", "No"]),
                "MultipleLines": rng.choice(["Yes", "No", "No phone service"]),
                "InternetService": rng.choice(["DSL", "Fiber optic", "No"]),
                "OnlineSecurity": rng.choice(["Yes", "No", "No internet service"]),
                "OnlineBackup": rng.choice(["Yes", "No", "No internet service"]),
                "DeviceProtection": rng.choice(["Yes", "No", "No internet service"]),
                "TechSupport": rng.choice(["Yes", "No", "No internet service"]),
                "StreamingTV": rng.choice(["Yes", "No", "No internet service"]),
                "StreamingMovies": rng.choice(["Yes", "No", "No internet service"]),
                "Contract": rng.choice(["Month-to-month", "One year", "Two year"]),
                "PaperlessBilling": rng.choice(["Yes", "No"]),
                "PaymentMethod": rng.choice(
                    [
                        "Electronic check",
                        "Mailed check",
                        "Bank transfer (automatic)",
                        "Credit card (automatic)",
                    ]
                ),
                "MonthlyCharges": round(rng.uniform(18.0, 120.0), 2),
                "TotalCharges": total_str,
                "Churn": churn,
            }
        )

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    return buf.getvalue()


@pytest.fixture()
def trained_model_path(sample_csv_bytes: bytes, tmp_path) -> str:
    """Train a real mini XGBoost pipeline on the sample CSV and persist it."""
    from sklearn.pipeline import Pipeline
    from xgboost import XGBClassifier

    from app.ml.preprocessing import build_preprocessing_pipeline, preprocess_dataframe

    df = pd.read_csv(io.BytesIO(sample_csv_bytes))
    _, y = preprocess_dataframe(df)

    X_raw = df.drop(columns=["customerID", "Churn"], errors="ignore").copy()
    X_raw["TotalCharges"] = pd.to_numeric(X_raw["TotalCharges"], errors="coerce").fillna(0.0)

    preprocessor = build_preprocessing_pipeline(df)
    pipeline = Pipeline(
        [
            ("preprocessor", preprocessor),
            (
                "classifier",
                XGBClassifier(
                    n_estimators=10,
                    max_depth=3,
                    random_state=42,
                    eval_metric="logloss",
                    use_label_encoder=False,
                ),
            ),
        ]
    )
    pipeline.fit(X_raw, y)

    model_path = str(tmp_path / "test_model.joblib")
    joblib.dump(pipeline, model_path)
    return model_path
