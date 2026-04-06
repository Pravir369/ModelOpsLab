"""Seed script for Model Ops Lab.

Downloads the Telco Customer Churn dataset, uploads it via the API, triggers
training, registers the model, and promotes it to production.

Usage (from the backend/ directory):
    python -m seed.seed_data
"""

import sys
import time
from pathlib import Path

import httpx

DATASET_URL = (
    "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d"
    "/master/data/Telco-Customer-Churn.csv"
)
API_BASE = "http://localhost:8000/api"
UPLOAD_DIR = Path("data/uploads")
CSV_PATH = UPLOAD_DIR / "telco_churn_seed.csv"


def _step(msg: str) -> None:
    print(f"\n{'='*60}\n  {msg}\n{'='*60}")


def download_dataset() -> Path:
    _step("Step 1: Downloading Telco Customer Churn dataset")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    if CSV_PATH.exists():
        print(f"  Dataset already exists at {CSV_PATH}, skipping download.")
        return CSV_PATH

    resp = httpx.get(DATASET_URL, follow_redirects=True, timeout=60)
    resp.raise_for_status()
    CSV_PATH.write_bytes(resp.content)
    print(f"  Saved {len(resp.content):,} bytes → {CSV_PATH}")
    return CSV_PATH


def upload_dataset(client: httpx.Client) -> dict:
    _step("Step 2: Uploading dataset to API")
    with open(CSV_PATH, "rb") as f:
        resp = client.post(
            f"{API_BASE}/datasets/",
            files={"file": ("telco_churn_seed.csv", f, "text/csv")},
            params={"name": "telco-churn", "description": "Telco Customer Churn seed dataset"},
            timeout=60,
        )
    resp.raise_for_status()
    dataset = resp.json()
    print(f"  Dataset created: id={dataset['id']}, version={dataset.get('version')}")
    return dataset


def start_training(client: httpx.Client, dataset_id: str) -> dict:
    _step("Step 3: Starting training run")
    resp = client.post(
        f"{API_BASE}/training/",
        json={
            "dataset_version_id": dataset_id,
            "model_type": "xgboost",
            "hyperparameters": {},
        },
        timeout=300,
    )
    resp.raise_for_status()
    run = resp.json()
    run_id = run["id"]
    print(f"  Training run created: id={run_id}, status={run.get('status')}")

    # Poll until completed or failed
    for _ in range(120):
        status_resp = client.get(f"{API_BASE}/training/{run_id}", timeout=30)
        status_resp.raise_for_status()
        run = status_resp.json()
        status = run.get("status")
        if status == "completed":
            print(f"  Training completed! ROC-AUC={run.get('metrics', {}).get('roc_auc')}")
            return run
        if status == "failed":
            print(f"  Training FAILED: {run.get('notes')}")
            sys.exit(1)
        print(f"  Status: {status} — waiting...")
        time.sleep(5)

    print("  Timed out waiting for training to complete.")
    sys.exit(1)


def register_model(client: httpx.Client, training_run: dict) -> dict:
    _step("Step 4: Registering model in registry")
    resp = client.post(
        f"{API_BASE}/registry/register",
        json={
            "training_run_id": training_run["id"],
            "name": "churn-model",
            "stage": "staging",
            "promoted_by": "seed-script",
            "promotion_reason": "Initial seed model from Telco Customer Churn dataset",
        },
        timeout=30,
    )
    resp.raise_for_status()
    model = resp.json()
    print(f"  Model registered: id={model['id']}, version={model.get('version')}")
    return model


def promote_to_production(client: httpx.Client, model_id: str) -> dict:
    _step("Step 5: Promoting model to production")
    resp = client.put(
        f"{API_BASE}/registry/{model_id}/stage",
        json={"stage": "production"},
        timeout=30,
    )
    resp.raise_for_status()
    result = resp.json()
    print(f"  Model {model_id} promoted to production.")
    return result


def main() -> None:
    print("\n🚀 Model Ops Lab — Seed Script\n")

    download_dataset()

    with httpx.Client() as client:
        dataset = upload_dataset(client)
        training_run = start_training(client, dataset["id"])
        model = register_model(client, training_run)
        promote_to_production(client, model["id"])

    _step("Done! Seed completed successfully.")


if __name__ == "__main__":
    main()
