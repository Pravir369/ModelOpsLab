import uuid

import pytest


def test_load_sample_telco_dataset(client):
    resp = client.post("/api/datasets/load-sample")
    if resp.status_code == 404:
        pytest.skip("Bundled Telco CSV not present in this checkout")
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "telco-churn"
    assert data["version"] == 1
    assert data["row_count"] > 0


def test_upload_dataset(client, sample_csv_bytes):
    resp = client.post(
        "/api/datasets/",
        files={"file": ("test.csv", sample_csv_bytes, "text/csv")},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert data["name"] == "test"
    assert data["version"] == 1
    assert data["row_count"] == 50
    assert "schema_info" in data


def test_list_datasets(client, sample_csv_bytes):
    client.post(
        "/api/datasets/",
        files={"file": ("test.csv", sample_csv_bytes, "text/csv")},
    )
    resp = client.get("/api/datasets/")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1


def test_get_dataset_detail(client, sample_csv_bytes):
    upload_resp = client.post(
        "/api/datasets/",
        files={"file": ("test.csv", sample_csv_bytes, "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    resp = client.get(f"/api/datasets/{dataset_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == dataset_id


def test_delete_dataset(client, sample_csv_bytes):
    upload_resp = client.post(
        "/api/datasets/",
        files={"file": ("test.csv", sample_csv_bytes, "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    del_resp = client.delete(f"/api/datasets/{dataset_id}")
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/datasets/{dataset_id}")
    assert get_resp.status_code == 404
