"""Integration tests exercising the REST API via TestClient."""


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"


def test_upload_dataset(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        resp = client.post(
            "/api/datasets/",
            files={"file": ("churn.csv", f, "text/csv")},
        )
    assert resp.status_code == 201
    data = resp.json()
    assert data["row_count"] == 20
    assert data["column_count"] == 21


def test_list_datasets(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        client.post("/api/datasets/",
                     files={"file": ("churn.csv", f, "text/csv")})
    resp = client.get("/api/datasets/")
    assert resp.status_code == 200
    assert len(resp.json()) > 0


def test_start_training_via_api(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        upload_resp = client.post(
            "/api/datasets/",
            files={"file": ("churn.csv", f, "text/csv")},
        )
    dataset_id = upload_resp.json()["id"]

    train_resp = client.post("/api/training/", json={
        "dataset_version_id": dataset_id,
    })
    assert train_resp.status_code == 201
    body = train_resp.json()
    assert body["status"] == "completed"
    assert "roc_auc" in body["metrics"]


def test_register_and_promote_model(client, sample_csv_path):
    # Upload
    with open(sample_csv_path, "rb") as f:
        ds = client.post("/api/datasets/",
                         files={"file": ("churn.csv", f, "text/csv")}).json()

    # Train
    run = client.post("/api/training/", json={
        "dataset_version_id": ds["id"],
    }).json()

    # Register
    reg_resp = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    })
    assert reg_resp.status_code == 201
    model = reg_resp.json()
    assert model["stage"] == "staging"

    # Promote
    promo_resp = client.put(f"/api/registry/{model['id']}/stage", json={
        "stage": "production",
    })
    assert promo_resp.status_code == 200
    assert promo_resp.json()["stage"] == "production"
