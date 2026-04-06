"""API tests for /api/registry endpoints."""


def _upload_and_train(client, sample_csv_path):
    """Helper: upload dataset and train a model, return (dataset_json, run_json)."""
    with open(sample_csv_path, "rb") as f:
        ds = client.post(
            "/api/datasets/", files={"file": ("churn.csv", f, "text/csv")}
        ).json()

    run = client.post("/api/training/", json={
        "dataset_version_id": ds["id"],
    }).json()
    return ds, run


def test_register_model(client, sample_csv_path):
    _, run = _upload_and_train(client, sample_csv_path)

    resp = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    })
    assert resp.status_code == 201
    model = resp.json()
    assert model["stage"] == "staging"
    assert model["version"] == 1
    assert model["name"] == "churn-model"


def test_promote_to_production(client, sample_csv_path):
    _, run = _upload_and_train(client, sample_csv_path)

    reg = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    }).json()

    resp = client.put(f"/api/registry/{reg['id']}/stage", json={
        "stage": "production",
    })
    assert resp.status_code == 200
    assert resp.json()["stage"] == "production"


def test_promote_demotes_current_production(client, sample_csv_path):
    _, run = _upload_and_train(client, sample_csv_path)

    m1 = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    }).json()

    m2 = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    }).json()

    client.put(f"/api/registry/{m1['id']}/stage", json={"stage": "production"})
    client.put(f"/api/registry/{m2['id']}/stage", json={"stage": "production"})

    old = client.get(f"/api/registry/{m1['id']}").json()
    new = client.get(f"/api/registry/{m2['id']}").json()

    assert old["stage"] == "archived"
    assert new["stage"] == "production"


def test_rollback(client, sample_csv_path):
    _, run = _upload_and_train(client, sample_csv_path)

    m1 = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    }).json()

    m2 = client.post("/api/registry/register", json={
        "training_run_id": run["id"],
        "name": "churn-model",
        "stage": "staging",
    }).json()

    client.put(f"/api/registry/{m1['id']}/stage", json={"stage": "production"})
    client.put(f"/api/registry/{m2['id']}/stage", json={"stage": "production"})

    rollback_resp = client.post("/api/registry/rollback/churn-model")
    assert rollback_resp.status_code == 200
    rb = rollback_resp.json()
    assert rb["new_production_stage"] == "production"

    v1 = client.get(f"/api/registry/{m1['id']}").json()
    v2 = client.get(f"/api/registry/{m2['id']}").json()
    assert v1["stage"] == "production"
    assert v2["stage"] == "archived"
