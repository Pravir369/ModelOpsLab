"""Shared test fixtures for the Model Ops Lab backend test suite.

Patches PostgreSQL-specific column types (JSONB, UUID) so that all SQLAlchemy
models work transparently with an in-memory SQLite database.
"""
import io
import os
import random
import uuid

import joblib
import numpy as np
import pandas as pd
import pytest
from sqlalchemy import JSON, String, create_engine, event
from sqlalchemy.orm import sessionmaker

# ---------------------------------------------------------------------------
# Patch PostgreSQL dialect types BEFORE any model module is imported
# ---------------------------------------------------------------------------
import sqlalchemy.dialects.postgresql as _pg

_pg.JSONB = JSON  # type: ignore[attr-defined]
_OrigUUID = _pg.UUID


class _SQLiteUUID(String):
    """Store UUIDs as 36-char strings in SQLite."""

    def __init__(self, *args, **kwargs):
        kwargs.pop("as_uuid", None)
        super().__init__(length=36)


_pg.UUID = _SQLiteUUID  # type: ignore[attr-defined,misc]

# Now it's safe to import application code ---------------------------------
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

# ---------------------------------------------------------------------------
# Database engine / session for tests
# ---------------------------------------------------------------------------
SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test.db"):
        os.remove("./test.db")


@pytest.fixture()
def db():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db):
    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_csv_bytes() -> bytes:
    """Generate a 50-row synthetic Telco Churn CSV with realistic values."""
    rng = random.Random(42)

    rows = []
    for i in range(50):
        tenure = rng.randint(0, 72)
        monthly = round(rng.uniform(18.0, 118.0), 2)

        # Introduce a few space-only TotalCharges to test edge-case cleaning
        if i % 15 == 0:
            total_charges = " "
        else:
            total_charges = str(round(tenure * monthly + rng.uniform(-50, 50), 2))

        rows.append({
            "customerID": f"CUST-{i:04d}",
            "gender": rng.choice(["Male", "Female"]),
            "SeniorCitizen": rng.choice([0, 1]),
            "Partner": rng.choice(["Yes", "No"]),
            "Dependents": rng.choice(["Yes", "No"]),
            "tenure": tenure,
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
            "PaymentMethod": rng.choice([
                "Electronic check",
                "Mailed check",
                "Bank transfer (automatic)",
                "Credit card (automatic)",
            ]),
            "MonthlyCharges": monthly,
            "TotalCharges": total_charges,
            "Churn": rng.choice(["Yes", "No"]),
        })

    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    return buf.getvalue()


@pytest.fixture()
def sample_df(sample_csv_bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(sample_csv_bytes))


@pytest.fixture()
def trained_model_path(sample_csv_bytes, tmp_path):
    """Train a real mini XGBoost pipeline on the sample data and persist it."""
    from app.ml.preprocessing import build_preprocessing_pipeline
    from sklearn.pipeline import Pipeline
    from xgboost import XGBClassifier

    df = pd.read_csv(io.BytesIO(sample_csv_bytes))
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0.0)

    target_col = "Churn"
    y = df[target_col].map({"Yes": 1, "No": 0}).astype(int)
    X = df.drop(columns=["customerID", target_col], errors="ignore")

    preprocessor = build_preprocessing_pipeline(df)
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", XGBClassifier(
            n_estimators=10,
            max_depth=3,
            learning_rate=0.3,
            use_label_encoder=False,
            eval_metric="logloss",
            random_state=42,
        )),
    ])
    pipeline.fit(X, y)

    model_path = str(tmp_path / "test_model.joblib")
    joblib.dump(pipeline, model_path)
    return model_path
