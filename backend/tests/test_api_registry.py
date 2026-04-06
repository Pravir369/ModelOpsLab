import uuid

from app.models.dataset import DatasetVersion
from app.models.model_registry import RegisteredModel
from app.models.training_run import TrainingRun


def _seed_completed_run(db, artifact_path: str = "/tmp/fake.joblib"):
    """Insert a DatasetVersion and a completed TrainingRun, return (ds, run)."""
    ds = DatasetVersion(
        name="reg-test",
        version=1,
        file_hash="abc123",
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
        metrics={"roc_auc": 0.85, "accuracy": 0.80},
        feature_importance={"tenure": 0.3, "MonthlyCharges": 0.2},
        artifact_path=artifact_path,
        status="completed",
    )
    db.add(run)
    db.commit()
    db.refresh(ds)
    db.refresh(run)
    return ds, run


def test_register_model(client, db, trained_model_path):
    _, run = _seed_completed_run(db, artifact_path=trained_model_path)

    resp = client.post(
        "/api/registry/register",
        json={
            "training_run_id": str(run.id),
            "name": "churn-model",
            "stage": "staging",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["stage"] == "staging"
    assert data["version"] == 1


def test_promote_to_production(client, db, trained_model_path):
    _, run = _seed_completed_run(db, artifact_path=trained_model_path)

    reg_resp = client.post(
        "/api/registry/register",
        json={"training_run_id": str(run.id), "name": "churn-model", "stage": "staging"},
    )
    model_id = reg_resp.json()["id"]

    resp = client.put(
        f"/api/registry/{model_id}/stage",
        json={"stage": "production"},
    )
    assert resp.status_code == 200
    assert resp.json()["stage"] == "production"


def test_promote_demotes_current_production(client, db, trained_model_path):
    _, run = _seed_completed_run(db, artifact_path=trained_model_path)

    reg1 = client.post(
        "/api/registry/register",
        json={"training_run_id": str(run.id), "name": "churn-model", "stage": "staging"},
    ).json()
    client.put(f"/api/registry/{reg1['id']}/stage", json={"stage": "production"})

    reg2 = client.post(
        "/api/registry/register",
        json={"training_run_id": str(run.id), "name": "churn-model", "stage": "staging"},
    ).json()
    client.put(f"/api/registry/{reg2['id']}/stage", json={"stage": "production"})

    old = client.get(f"/api/registry/{reg1['id']}").json()
    assert old["stage"] == "archived"

    new = client.get(f"/api/registry/{reg2['id']}").json()
    assert new["stage"] == "production"


def test_rollback(client, db, trained_model_path):
    _, run = _seed_completed_run(db, artifact_path=trained_model_path)

    v1 = client.post(
        "/api/registry/register",
        json={"training_run_id": str(run.id), "name": "churn-model", "stage": "staging"},
    ).json()
    client.put(f"/api/registry/{v1['id']}/stage", json={"stage": "production"})

    v2 = client.post(
        "/api/registry/register",
        json={"training_run_id": str(run.id), "name": "churn-model", "stage": "staging"},
    ).json()
    client.put(f"/api/registry/{v2['id']}/stage", json={"stage": "production"})

    rollback_resp = client.post("/api/registry/rollback/churn-model")
    assert rollback_resp.status_code == 200
    assert rollback_resp.json()["restored_model_id"] == v1["id"]

    restored = client.get(f"/api/registry/{v1['id']}").json()
    assert restored["stage"] == "production"
