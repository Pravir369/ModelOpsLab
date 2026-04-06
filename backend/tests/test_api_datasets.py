"""API tests for /api/datasets endpoints."""

import uuid


def test_upload_dataset(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        resp = client.post(
            "/api/datasets/",
            files={"file": ("churn.csv", f, "text/csv")},
        )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["name"] == "churn"
    assert data["version"] == 1
    assert data["row_count"] == 50
    assert "schema_info" in data


def test_list_datasets(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        client.post("/api/datasets/", files={"file": ("churn.csv", f, "text/csv")})

    resp = client.get("/api/datasets/")
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list)
    assert len(items) == 1
    assert items[0]["name"] == "churn"


def test_get_dataset_detail(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        upload = client.post(
            "/api/datasets/", files={"file": ("churn.csv", f, "text/csv")}
        ).json()

    resp = client.get(f"/api/datasets/{upload['id']}")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["id"] == upload["id"]
    assert detail["target_column"] == "Churn"
    assert detail["row_count"] == 50


def test_delete_dataset(client, sample_csv_path):
    with open(sample_csv_path, "rb") as f:
        upload = client.post(
            "/api/datasets/", files={"file": ("churn.csv", f, "text/csv")}
        ).json()

    del_resp = client.delete(f"/api/datasets/{upload['id']}")
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/datasets/{upload['id']}")
    assert get_resp.status_code == 404
