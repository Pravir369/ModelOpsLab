import uuid

import pytest

from app.models.model_registry import RegisteredModel
from app.models.training_run import TrainingRun


def _create_completed_run(db, trained_model_path) -> str:
    """Insert a minimal completed training run directly into the DB."""
    run = TrainingRun(
        id=uuid.uuid4(),
        dataset_version_id=uuid.uuid4(),
        status="completed",
        model_type="xgboost",
        hyperparameters={"n_estimators": 10},
        metrics={"roc_auc": 0.85, "accuracy": 0.80},
        feature_importance={"tenure": 0.3, "MonthlyCharges": 0.2},
        artifact_path=trained_model_path,
    )
    db.add(run)
    db.flush()
    return str(run.id)


class TestRegistryAPI:
    def test_register_model(self, client, db, trained_model_path):
        run_id = _create_completed_run(db, trained_model_path)

        resp = client.post("/api/registry/register", json={
            "training_run_id": run_id,
            "name": "churn-model",
            "stage": "staging",
        })
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "churn-model"
        assert body["stage"] == "staging"
        assert body["version"] == 1

    def test_promote_to_production(self, client, db, trained_model_path):
        run_id = _create_completed_run(db, trained_model_path)
        reg = client.post("/api/registry/register", json={
            "training_run_id": run_id,
            "name": "churn-model",
            "stage": "staging",
        })
        model_id = reg.json()["id"]

        resp = client.put(f"/api/registry/{model_id}/stage", json={
            "stage": "production",
        })
        assert resp.status_code == 200
        assert resp.json()["stage"] == "production"

    def test_promote_demotes_current_production(self, client, db, trained_model_path):
        run_id_1 = _create_completed_run(db, trained_model_path)
        run_id_2 = _create_completed_run(db, trained_model_path)

        r1 = client.post("/api/registry/register", json={
            "training_run_id": run_id_1, "name": "churn-model", "stage": "staging",
        })
        m1_id = r1.json()["id"]
        client.put(f"/api/registry/{m1_id}/stage", json={"stage": "production"})

        r2 = client.post("/api/registry/register", json={
            "training_run_id": run_id_2, "name": "churn-model", "stage": "staging",
        })
        m2_id = r2.json()["id"]
        client.put(f"/api/registry/{m2_id}/stage", json={"stage": "production"})

        old = client.get(f"/api/registry/{m1_id}")
        assert old.json()["stage"] == "archived"

        new = client.get(f"/api/registry/{m2_id}")
        assert new.json()["stage"] == "production"

    def test_rollback(self, client, db, trained_model_path):
        run_id_1 = _create_completed_run(db, trained_model_path)
        run_id_2 = _create_completed_run(db, trained_model_path)

        r1 = client.post("/api/registry/register", json={
            "training_run_id": run_id_1, "name": "churn-model", "stage": "staging",
        })
        m1_id = r1.json()["id"]
        client.put(f"/api/registry/{m1_id}/stage", json={"stage": "production"})

        r2 = client.post("/api/registry/register", json={
            "training_run_id": run_id_2, "name": "churn-model", "stage": "staging",
        })
        m2_id = r2.json()["id"]
        client.put(f"/api/registry/{m2_id}/stage", json={"stage": "production"})

        resp = client.post("/api/registry/rollback/churn-model")
        assert resp.status_code == 200
        body = resp.json()
        assert body["restored_model_id"] == m1_id
        assert body["new_production_stage"] == "production"
