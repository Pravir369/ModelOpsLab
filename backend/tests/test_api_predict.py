import uuid

from app.models.dataset import DatasetVersion
from app.models.model_registry import RegisteredModel
from app.models.training_run import TrainingRun


def _setup_production_model(db, model_path: str):
    """Insert a full chain of DB records pointing to a real model artifact."""
    ds = DatasetVersion(
        name="pred-test",
        version=1,
        file_hash="xyz",
        file_path="/tmp/nonexistent.csv",
        row_count=50,
        column_count=21,
        schema_info={"tenure": "int64"},
        column_stats={"tenure": {"mean": 32.0, "std": 24.0}},
        target_column="Churn",
    )
    db.add(ds)
    db.flush()

    run = TrainingRun(
        dataset_version_id=ds.id,
        model_type="xgboost",
        hyperparameters={"n_estimators": 10},
        metrics={"roc_auc": 0.85},
        artifact_path=model_path,
        status="completed",
    )
    db.add(run)
    db.flush()

    model = RegisteredModel(
        training_run_id=run.id,
        name="churn-model",
        version=1,
        stage="production",
        artifact_path=model_path,
        metrics_snapshot={"roc_auc": 0.85},
    )
    db.add(model)
    db.commit()
    return model


_SAMPLE_INPUT = {
    "gender": "Female",
    "senior_citizen": 0,
    "partner": "Yes",
    "dependents": "No",
    "tenure": 12,
    "phone_service": "Yes",
    "multiple_lines": "No",
    "internet_service": "DSL",
    "online_security": "No",
    "online_backup": "Yes",
    "device_protection": "No",
    "tech_support": "No",
    "streaming_tv": "No",
    "streaming_movies": "No",
    "contract": "Month-to-month",
    "paperless_billing": "Yes",
    "payment_method": "Electronic check",
    "monthly_charges": 29.85,
    "total_charges": 350.0,
}


def test_predict_no_production_model(client):
    resp = client.post("/api/predict/", json=_SAMPLE_INPUT)
    assert resp.status_code == 404


def test_predict_success(client, db, trained_model_path):
    _setup_production_model(db, trained_model_path)

    resp = client.post("/api/predict/", json=_SAMPLE_INPUT)
    assert resp.status_code == 201
    data = resp.json()
    assert "prediction" in data
    assert data["prediction"] in (0, 1)
    assert 0.0 <= data["churn_probability"] <= 1.0
    assert data["model_name"] == "churn-model"


def test_batch_predict(client, db, trained_model_path):
    _setup_production_model(db, trained_model_path)

    resp = client.post(
        "/api/predict/batch",
        json={"records": [_SAMPLE_INPUT, _SAMPLE_INPUT, _SAMPLE_INPUT]},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["total_records"] == 3
    assert len(data["predictions"]) == 3
