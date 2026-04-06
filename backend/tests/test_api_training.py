"""API tests for /api/training endpoints."""

import uuid


def test_create_training_run(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        ds = client.post(
            "/api/datasets/", files={"file": ("churn.csv", f, "text/csv")}
        ).json()

    resp = client.post("/api/training/", json={
        "dataset_version_id": ds["id"],
    })
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] in ("completed", "running")
    assert "roc_auc" in body.get("metrics", {})


def test_list_training_runs(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        ds = client.post(
            "/api/datasets/", files={"file": ("churn.csv", f, "text/csv")}
        ).json()

    client.post("/api/training/", json={"dataset_version_id": ds["id"]})

    resp = client.get("/api/training/")
    assert resp.status_code == 200
    runs = resp.json()
    assert isinstance(runs, list)
    assert len(runs) >= 1


def test_get_training_run_not_found(client):
    resp = client.get(f"/api/training/{uuid.uuid4()}")
    assert resp.status_code == 404
