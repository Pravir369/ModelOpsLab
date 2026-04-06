"""Shared test fixtures for Model Ops Lab backend."""

import csv
import io
import os
import random
import tempfile
import uuid

# ---------------------------------------------------------------------------
# Environment overrides – MUST happen before any app modules are imported so
# that ``app.config.Settings`` picks them up.
# ---------------------------------------------------------------------------
_test_tmpdir = tempfile.mkdtemp(prefix="modelops_test_")
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["MLFLOW_TRACKING_URI"] = ""
os.environ["UPLOAD_DIR"] = os.path.join(_test_tmpdir, "uploads")
os.environ["MODEL_ARTIFACT_DIR"] = os.path.join(_test_tmpdir, "models")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# ---------------------------------------------------------------------------
# Compile PostgreSQL-specific column types to SQLite equivalents.
# ---------------------------------------------------------------------------


@compiles(PG_UUID, "sqlite")
def _compile_uuid_sqlite(type_, compiler, **kw):
    return "VARCHAR(36)"


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return "TEXT"


# ---------------------------------------------------------------------------
# Now it is safe to import application modules.
# ---------------------------------------------------------------------------
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

# ---------------------------------------------------------------------------
# Sample Telco-Churn CSV data – 50 rows with realistic values.
# Row 18 has TotalCharges=" " to test the space→0 edge case.
# Row 35 has TotalCharges="  " (double space) for a second edge-case.
# ---------------------------------------------------------------------------
_CSV_COLUMNS = [
    "customerID", "gender", "SeniorCitizen", "Partner", "Dependents",
    "tenure", "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
    "StreamingTV", "StreamingMovies", "Contract", "PaperlessBilling",
    "PaymentMethod", "MonthlyCharges", "TotalCharges", "Churn",
]

_CSV_ROWS = [
    # id,       gender, SC, Part, Dep, ten, PhSvc, MultLines,      ISvc,          OSec,    OBak,    DProt,   TSup,    STV,     SMov,    Contract,          PBill, PayMethod,                    MChg,    TChg,    Churn
    ["0001", "Female", 0, "Yes", "No",   1, "No",  "No phone service", "DSL",         "No",  "Yes", "No",  "No",  "No",  "No",  "Month-to-month", "Yes", "Electronic check",           29.85,   29.85, "No"],
    ["0002", "Male",   0, "No",  "No",  34, "Yes", "No",               "DSL",         "Yes", "No",  "Yes", "No",  "No",  "No",  "One year",        "No",  "Mailed check",               56.95, 1889.50, "No"],
    ["0003", "Male",   0, "No",  "No",   2, "Yes", "No",               "DSL",         "Yes", "Yes", "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Mailed check",               53.85,  108.15, "Yes"],
    ["0004", "Male",   0, "No",  "No",  45, "No",  "No phone service", "DSL",         "Yes", "No",  "Yes", "Yes", "No",  "No",  "One year",        "No",  "Bank transfer (automatic)",  42.30, 1840.75, "No"],
    ["0005", "Female", 0, "No",  "No",   2, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           70.70,  151.65, "Yes"],
    ["0006", "Female", 0, "No",  "No",   8, "Yes", "Yes",              "Fiber optic", "No",  "No",  "Yes", "No",  "Yes", "Yes", "Month-to-month",  "Yes", "Electronic check",           99.65,  820.50, "Yes"],
    ["0007", "Male",   0, "No",  "Yes", 22, "Yes", "Yes",              "Fiber optic", "No",  "Yes", "No",  "No",  "Yes", "No",  "Month-to-month",  "Yes", "Credit card (automatic)",    89.10, 1949.40, "No"],
    ["0008", "Female", 0, "No",  "No",  10, "No",  "No phone service", "DSL",         "Yes", "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "No",  "Electronic check",           29.75,  301.90, "No"],
    ["0009", "Female", 0, "Yes", "No",  28, "Yes", "Yes",              "Fiber optic", "No",  "No",  "No",  "Yes", "Yes", "Yes", "Month-to-month",  "Yes", "Electronic check",          104.80, 3046.05, "Yes"],
    ["0010", "Male",   1, "No",  "No",  62, "Yes", "No",               "DSL",         "Yes", "Yes", "No",  "No",  "No",  "No",  "One year",        "No",  "Bank transfer (automatic)",  56.15, 3487.95, "No"],
    ["0011", "Male",   0, "Yes", "Yes", 13, "Yes", "No",               "DSL",         "Yes", "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           49.95,  587.45, "No"],
    ["0012", "Female", 0, "No",  "No",  16, "Yes", "No",               "No",          "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "Two year", "No", "Mailed check", 18.95, 326.80, "No"],
    ["0013", "Male",   0, "No",  "No",  58, "Yes", "Yes",              "Fiber optic", "No",  "No",  "No",  "No",  "Yes", "No",  "One year",        "No",  "Credit card (automatic)",    75.35, 4393.75, "No"],
    ["0014", "Female", 1, "Yes", "No",  49, "Yes", "Yes",              "Fiber optic", "No",  "Yes", "Yes", "No",  "Yes", "Yes", "Month-to-month",  "Yes", "Bank transfer (automatic)", 100.35, 5036.30, "No"],
    ["0015", "Male",   0, "No",  "No",  25, "Yes", "No",               "Fiber optic", "Yes", "No",  "Yes", "Yes", "Yes", "No",  "Month-to-month",  "Yes", "Electronic check",           91.00, 2185.10, "No"],
    ["0016", "Female", 1, "Yes", "No",  69, "Yes", "Yes",              "DSL",         "Yes", "Yes", "Yes", "Yes", "Yes", "Yes", "Two year",        "No",  "Credit card (automatic)",    78.70, 5681.10, "No"],
    ["0017", "Male",   0, "Yes", "No",  52, "Yes", "No",               "No",          "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "No internet service", "Two year", "No", "Bank transfer (automatic)", 19.70, 959.65, "No"],
    ["0018", "Female", 0, "No",  "No",   1, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           73.35,    " ",  "Yes"],
    ["0019", "Male",   0, "No",  "No",  10, "Yes", "No",               "DSL",         "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "No",  "Mailed check",               44.20,  447.25, "Yes"],
    ["0020", "Female", 0, "Yes", "Yes", 72, "Yes", "Yes",              "Fiber optic", "No",  "Yes", "Yes", "Yes", "Yes", "Yes", "Two year",        "Yes", "Credit card (automatic)",   110.50, 8003.70, "No"],
    ["0021", "Male",   0, "No",  "No",   5, "Yes", "No",               "DSL",         "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           45.50,  227.50, "Yes"],
    ["0022", "Female", 0, "Yes", "Yes", 40, "Yes", "Yes",              "DSL",         "Yes", "Yes", "Yes", "Yes", "No",  "No",  "One year",        "No",  "Bank transfer (automatic)",  70.40, 2816.00, "No"],
    ["0023", "Male",   1, "No",  "No",   3, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           74.40,  223.20, "Yes"],
    ["0024", "Female", 0, "No",  "No",  18, "Yes", "Yes",              "DSL",         "Yes", "No",  "No",  "Yes", "No",  "No",  "Month-to-month",  "No",  "Mailed check",               54.45,  980.10, "No"],
    ["0025", "Male",   0, "Yes", "No",  55, "Yes", "No",               "Fiber optic", "Yes", "Yes", "No",  "Yes", "No",  "Yes", "One year",        "Yes", "Credit card (automatic)",    95.50, 5252.50, "No"],
    ["0026", "Female", 0, "No",  "No",   7, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "Yes", "No",  "Month-to-month",  "Yes", "Electronic check",           80.65,  564.55, "Yes"],
    ["0027", "Male",   0, "Yes", "Yes", 33, "No",  "No phone service", "DSL",         "Yes", "Yes", "Yes", "Yes", "No",  "No",  "Two year",        "No",  "Mailed check",               40.25, 1328.25, "No"],
    ["0028", "Female", 1, "No",  "No",  14, "Yes", "Yes",              "Fiber optic", "No",  "No",  "Yes", "No",  "Yes", "Yes", "Month-to-month",  "Yes", "Electronic check",          103.50, 1449.00, "Yes"],
    ["0029", "Male",   0, "No",  "No",  67, "Yes", "Yes",              "DSL",         "Yes", "Yes", "No",  "Yes", "Yes", "Yes", "Two year",        "No",  "Bank transfer (automatic)",  82.75, 5544.25, "No"],
    ["0030", "Female", 0, "Yes", "No",  20, "Yes", "No",               "DSL",         "No",  "Yes", "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Mailed check",               44.95,  899.00, "No"],
    ["0031", "Male",   0, "No",  "No",   4, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           69.40,  277.60, "Yes"],
    ["0032", "Female", 0, "No",  "Yes", 47, "Yes", "Yes",              "DSL",         "Yes", "Yes", "Yes", "No",  "Yes", "No",  "One year",        "No",  "Credit card (automatic)",    71.80, 3374.60, "No"],
    ["0033", "Male",   1, "Yes", "No",  60, "Yes", "No",               "Fiber optic", "Yes", "No",  "Yes", "Yes", "No",  "Yes", "Two year",        "Yes", "Bank transfer (automatic)",  94.20, 5652.00, "No"],
    ["0034", "Female", 0, "No",  "No",  11, "Yes", "Yes",              "DSL",         "No",  "No",  "No",  "No",  "Yes", "Yes", "Month-to-month",  "Yes", "Electronic check",           76.40,  840.40, "Yes"],
    ["0035", "Male",   0, "Yes", "No",   1, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           70.15,   "  ",  "Yes"],
    ["0036", "Female", 0, "No",  "No",  36, "Yes", "Yes",              "DSL",         "Yes", "Yes", "No",  "Yes", "No",  "No",  "One year",        "No",  "Mailed check",               61.30, 2206.80, "No"],
    ["0037", "Male",   0, "No",  "Yes", 50, "No",  "No phone service", "DSL",         "Yes", "No",  "Yes", "No",  "Yes", "No",  "Two year",        "No",  "Bank transfer (automatic)",  45.10, 2255.00, "No"],
    ["0038", "Female", 0, "Yes", "No",   6, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "Yes", "Month-to-month",  "Yes", "Electronic check",           79.85,  479.10, "Yes"],
    ["0039", "Male",   1, "No",  "No",  42, "Yes", "Yes",              "Fiber optic", "Yes", "Yes", "Yes", "Yes", "No",  "No",  "One year",        "No",  "Credit card (automatic)",    99.90, 4195.80, "No"],
    ["0040", "Female", 0, "No",  "No",  30, "Yes", "No",               "DSL",         "No",  "Yes", "No",  "Yes", "No",  "No",  "Month-to-month",  "No",  "Mailed check",               50.60, 1518.00, "No"],
    ["0041", "Male",   0, "Yes", "Yes", 15, "Yes", "No",               "DSL",         "Yes", "No",  "Yes", "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           55.10,  826.50, "No"],
    ["0042", "Female", 0, "No",  "No",   9, "Yes", "Yes",              "Fiber optic", "No",  "No",  "No",  "No",  "Yes", "Yes", "Month-to-month",  "Yes", "Electronic check",           98.00,  882.00, "Yes"],
    ["0043", "Male",   0, "No",  "No",  38, "Yes", "No",               "DSL",         "Yes", "Yes", "No",  "Yes", "No",  "No",  "One year",        "No",  "Bank transfer (automatic)",  58.85, 2236.30, "No"],
    ["0044", "Female", 1, "Yes", "No",  65, "Yes", "Yes",              "Fiber optic", "No",  "Yes", "Yes", "Yes", "Yes", "Yes", "Two year",        "Yes", "Credit card (automatic)",   115.20, 7488.00, "No"],
    ["0045", "Male",   0, "No",  "No",  12, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           69.55,  834.60, "Yes"],
    ["0046", "Female", 0, "Yes", "Yes", 24, "No",  "No phone service", "DSL",         "Yes", "Yes", "No",  "No",  "No",  "No",  "One year",        "No",  "Mailed check",               35.10,  842.40, "No"],
    ["0047", "Male",   0, "No",  "No",  56, "Yes", "Yes",              "DSL",         "Yes", "No",  "Yes", "Yes", "Yes", "Yes", "Two year",        "No",  "Bank transfer (automatic)",  85.40, 4782.40, "No"],
    ["0048", "Female", 0, "No",  "No",   3, "Yes", "No",               "Fiber optic", "No",  "No",  "No",  "No",  "No",  "No",  "Month-to-month",  "Yes", "Electronic check",           71.25,  213.75, "Yes"],
    ["0049", "Male",   0, "Yes", "No",  44, "Yes", "No",               "DSL",         "Yes", "Yes", "Yes", "No",  "No",  "Yes", "One year",        "No",  "Credit card (automatic)",    69.45, 3055.80, "No"],
    ["0050", "Female", 0, "No",  "Yes", 19, "Yes", "Yes",              "Fiber optic", "No",  "No",  "Yes", "No",  "Yes", "No",  "Month-to-month",  "Yes", "Electronic check",           88.15, 1674.85, "No"],
]


def _build_csv_text() -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(_CSV_COLUMNS)
    for row in _CSV_ROWS:
        writer.writerow(row)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session(test_engine):
    session = sessionmaker(bind=test_engine)()
    yield session
    session.rollback()
    session.close()


@pytest.fixture()
def upload_dir(tmp_path, monkeypatch):
    d = str(tmp_path / "uploads")
    os.makedirs(d, exist_ok=True)
    monkeypatch.setattr("app.services.dataset_service.UPLOAD_DIR", d)
    return d


@pytest.fixture()
def model_dir(tmp_path, monkeypatch):
    d = str(tmp_path / "models")
    os.makedirs(d, exist_ok=True)
    monkeypatch.setattr("app.config.settings.MODEL_ARTIFACT_DIR", d)
    return d


@pytest.fixture()
def sample_csv_path(tmp_path):
    path = tmp_path / "sample_churn.csv"
    path.write_text(_build_csv_text())
    return path


@pytest.fixture()
def sample_csv_bytes(sample_csv_path):
    return sample_csv_path.read_bytes()


@pytest.fixture()
def dataset_version(db_session, sample_csv_bytes, upload_dir):
    from app.services.dataset_service import save_and_register_dataset

    return save_and_register_dataset(
        db=db_session,
        file_content=sample_csv_bytes,
        original_filename="sample_churn.csv",
    )


@pytest.fixture()
def trained_model_path(sample_csv_path, tmp_path):
    """Train a real mini XGBoost pipeline on the sample CSV and save it."""
    import joblib
    import pandas as pd
    from sklearn.pipeline import Pipeline
    from xgboost import XGBClassifier

    from app.ml.preprocessing import build_preprocessing_pipeline, preprocess_dataframe

    df = pd.read_csv(sample_csv_path)
    _, y = preprocess_dataframe(df)

    X_raw = df.drop(columns=["customerID", "Churn"], errors="ignore")
    X_raw = X_raw.copy()
    X_raw["TotalCharges"] = pd.to_numeric(X_raw["TotalCharges"], errors="coerce").fillna(0.0)

    preprocessor = build_preprocessing_pipeline(df)
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", XGBClassifier(
            n_estimators=10, max_depth=3, learning_rate=0.3,
            use_label_encoder=False, eval_metric="logloss", random_state=42,
        )),
    ])
    pipeline.fit(X_raw, y)

    path = tmp_path / "test_model.joblib"
    joblib.dump(pipeline, str(path))
    return str(path)


@pytest.fixture()
def client(db_session, upload_dir, model_dir):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    original_startup = list(app.router.on_startup)
    app.router.on_startup.clear()

    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()
        app.router.on_startup.extend(original_startup)
