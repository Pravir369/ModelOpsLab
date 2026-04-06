"""API tests for /api/predict endpoints."""

import uuid

from app.models.model_registry import RegisteredModel
from app.models.training_run import TrainingRun


def _setup_production_model(db_session, trained_model_path):
    """Insert a completed training run and production-stage registered model."""
    run = TrainingRun(
        dataset_version_id=uuid.uuid4(),
        status="completed",
        model_type="xgboost",
        hyperparameters={},
        metrics={"roc_auc": 0.90},
        feature_importance={"tenure": 0.3, "MonthlyCharges": 0.7},
        artifact_path=trained_model_path,
    )
    db_session.add(run)
    db_session.commit()
    db_session.refresh(run)

    model = RegisteredModel(
        training_run_id=run.id,
        name="churn-model",
        version=1,
        stage="production",
        artifact_path=trained_model_path,
        metrics_snapshot=run.metrics,
    )
    db_session.add(model)
    db_session.commit()
    db_session.refresh(model)
    return model


def test_predict_no_production_model(client):
    resp = client.post("/api/predict/", json={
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
        "total_charges": 358.20,
    })
    assert resp.status_code == 404


def test_predict_success(client, db_session, trained_model_path):
    from app.routers.predict import _model_cache
    _model_cache.clear()

    _setup_production_model(db_session, trained_model_path)

    resp = client.post("/api/predict/", json={
        "gender": "Male",
        "senior_citizen": 0,
        "partner": "No",
        "dependents": "No",
        "tenure": 5,
        "phone_service": "Yes",
        "multiple_lines": "No",
        "internet_service": "DSL",
        "online_security": "No",
        "online_backup": "No",
        "device_protection": "No",
        "tech_support": "No",
        "streaming_tv": "No",
        "streaming_movies": "No",
        "contract": "Month-to-month",
        "paperless_billing": "Yes",
        "payment_method": "Electronic check",
        "monthly_charges": 45.50,
        "total_charges": 227.50,
    })
    assert resp.status_code == 201
    body = resp.json()
    assert "prediction" in body
    assert body["prediction"] in (0, 1)
    assert 0.0 <= body["churn_probability"] <= 1.0
    assert body["model_name"] == "churn-model"
    assert body["model_version"] == 1
    assert body["latency_ms"] >= 0


def test_batch_predict(client, db_session, trained_model_path):
    from app.routers.predict import _model_cache
    _model_cache.clear()

    _setup_production_model(db_session, trained_model_path)

    record = {
        "gender": "Female",
        "senior_citizen": 0,
        "partner": "Yes",
        "dependents": "No",
        "tenure": 24,
        "phone_service": "Yes",
        "multiple_lines": "Yes",
        "internet_service": "Fiber optic",
        "online_security": "No",
        "online_backup": "No",
        "device_protection": "Yes",
        "tech_support": "No",
        "streaming_tv": "Yes",
        "streaming_movies": "Yes",
        "contract": "Month-to-month",
        "paperless_billing": "Yes",
        "payment_method": "Electronic check",
        "monthly_charges": 99.65,
        "total_charges": 2391.60,
    }

    resp = client.post("/api/predict/batch", json={
        "records": [record, record, record],
    })
    assert resp.status_code == 201
    body = resp.json()
    assert body["total_records"] == 3
    assert len(body["predictions"]) == 3
    for p in body["predictions"]:
        assert p["prediction"] in (0, 1)
        assert 0.0 <= p["churn_probability"] <= 1.0
