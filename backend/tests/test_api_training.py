import uuid


def test_create_training_run(client, sample_csv_bytes):
    upload_resp = client.post(
        "/api/datasets/",
        files={"file": ("train.csv", sample_csv_bytes, "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    resp = client.post(
        "/api/training/",
        json={
            "dataset_version_id": dataset_id,
            "model_type": "xgboost",
            "hyperparameters": {"n_estimators": 10, "max_depth": 3},
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] in ("completed", "running", "failed")


def test_list_training_runs(client, sample_csv_bytes):
    upload_resp = client.post(
        "/api/datasets/",
        files={"file": ("train.csv", sample_csv_bytes, "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    client.post(
        "/api/training/",
        json={
            "dataset_version_id": dataset_id,
            "hyperparameters": {"n_estimators": 10, "max_depth": 3},
        },
    )

    resp = client.get("/api/training/")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_get_training_run_not_found(client):
    fake_id = str(uuid.uuid4())
    resp = client.get(f"/api/training/{fake_id}")
    assert resp.status_code == 404
