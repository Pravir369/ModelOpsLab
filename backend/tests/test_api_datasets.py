import uuid

import pytest


class TestDatasetUpload:
    def test_upload_dataset(self, client, sample_csv_bytes):
        resp = client.post(
            "/api/datasets/",
            files={"file": ("telco.csv", sample_csv_bytes, "text/csv")},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert "id" in body
        assert body["name"] == "telco"
        assert body["version"] == 1
        assert body["row_count"] == 50
        assert isinstance(body["schema_info"], dict)

    def test_list_datasets(self, client, sample_csv_bytes):
        client.post(
            "/api/datasets/",
            files={"file": ("list_test.csv", sample_csv_bytes, "text/csv")},
        )
        resp = client.get("/api/datasets/")
        assert resp.status_code == 200
        items = resp.json()
        assert isinstance(items, list)
        assert len(items) >= 1

    def test_get_dataset_detail(self, client, sample_csv_bytes):
        upload = client.post(
            "/api/datasets/",
            files={"file": ("detail.csv", sample_csv_bytes, "text/csv")},
        )
        ds_id = upload.json()["id"]

        resp = client.get(f"/api/datasets/{ds_id}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == ds_id
        assert body["target_column"] == "Churn"

    def test_delete_dataset(self, client, sample_csv_bytes):
        upload = client.post(
            "/api/datasets/",
            files={"file": ("todelete.csv", sample_csv_bytes, "text/csv")},
        )
        ds_id = upload.json()["id"]

        resp = client.delete(f"/api/datasets/{ds_id}")
        assert resp.status_code == 204

        resp = client.get(f"/api/datasets/{ds_id}")
        assert resp.status_code == 404
