import uuid

import pytest


def _upload_dataset(client, csv_bytes) -> str:
    resp = client.post(
        "/api/datasets/",
        files={"file": ("train_ds.csv", csv_bytes, "text/csv")},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


class TestTrainingAPI:
    def test_create_training_run(self, client, sample_csv_bytes):
        ds_id = _upload_dataset(client, sample_csv_bytes)

        resp = client.post("/api/training/", json={
            "dataset_version_id": ds_id,
            "model_type": "xgboost",
            "hyperparameters": {"n_estimators": 10, "max_depth": 3},
        })
        assert resp.status_code == 201
        body = resp.json()
        assert body["status"] in ("completed", "running", "failed")
        assert body["dataset_version_id"] == ds_id

    def test_list_training_runs(self, client, sample_csv_bytes):
        ds_id = _upload_dataset(client, sample_csv_bytes)
        client.post("/api/training/", json={
            "dataset_version_id": ds_id,
            "hyperparameters": {"n_estimators": 10, "max_depth": 3},
        })

        resp = client.get("/api/training/")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_training_run_not_found(self, client):
        fake_id = str(uuid.uuid4())
        resp = client.get(f"/api/training/{fake_id}")
        assert resp.status_code == 404
