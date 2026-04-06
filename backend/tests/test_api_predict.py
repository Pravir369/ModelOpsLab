import uuid

import pytest

from app.models.model_registry import RegisteredModel
from app.models.training_run import TrainingRun
from app.routers.predict import _model_cache


def _setup_production_model(db, artifact_path: str) -> str:
    """Insert a training run + production registered model pointing to a real artifact."""
    run = TrainingRun(
        id=uuid.uuid4(),
        dataset_version_id=uuid.uuid4(),
        status="completed",
        model_type="xgboost",
        hyperparameters={"n_estimators": 10},
        metrics={"roc_auc": 0.85},
        feature_importance={"tenure": 0.3},
        artifact_path=artifact_path,
    )
    db.add(run)
    db.flush()

    model = RegisteredModel(
        id=uuid.uuid4(),
        training_run_id=run.id,
        name="churn-model",
        version=1,
        stage="production",
        artifact_path=artifact_path,
        metrics_snapshot=run.metrics,
    )
    db.add(model)
    db.flush()
    return str(model.id)


@pytest.fixture(autouse=True)
def _clear_model_cache():
    """Prevent stale cached models from leaking between tests."""
    _model_cache.clear()
    yield
    _model_cache.clear()


class TestPredictAPI:
    def test_predict_no_production_model(self, client):
        resp = client.post("/api/predict/", json={})
        assert resp.status_code == 404

    def test_predict_success(self, client, db, trained_model_path):
        _setup_production_model(db, trained_model_path)

        resp = client.post("/api/predict/", json={
            "gender": "Male",
            "senior_citizen": 0,
            "partner": "Yes",
            "dependents": "No",
            "tenure": 24,
            "phone_service": "Yes",
            "multiple_lines": "No",
            "internet_service": "Fiber optic",
            "online_security": "No",
            "online_backup": "No",
            "device_protection": "Yes",
            "tech_support": "No",
            "streaming_tv": "Yes",
            "streaming_movies": "No",
            "contract": "Month-to-month",
            "paperless_billing": "Yes",
            "payment_method": "Electronic check",
            "monthly_charges": 70.35,
            "total_charges": 1397.47,
        })
        assert resp.status_code == 201
        body = resp.json()
        assert "prediction" in body
        assert body["prediction"] in (0, 1)
        assert 0.0 <= body["churn_probability"] <= 1.0
        assert body["model_name"] == "churn-model"

    def test_batch_predict(self, client, db, trained_model_path):
        _setup_production_model(db, trained_model_path)

        record = {
            "gender": "Female",
            "senior_citizen": 0,
            "partner": "No",
            "dependents": "No",
            "tenure": 5,
            "phone_service": "Yes",
            "multiple_lines": "No",
            "internet_service": "DSL",
            "online_security": "Yes",
            "online_backup": "No",
            "device_protection": "No",
            "tech_support": "No",
            "streaming_tv": "No",
            "streaming_movies": "No",
            "contract": "One year",
            "paperless_billing": "No",
            "payment_method": "Mailed check",
            "monthly_charges": 45.50,
            "total_charges": 227.50,
        }

        resp = client.post("/api/predict/batch", json={
            "records": [record, record, record],
        })
        assert resp.status_code == 201
        body = resp.json()
        assert body["total_records"] == 3
        assert len(body["predictions"]) == 3
