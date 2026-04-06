# Model Ops Lab

End-to-end MLOps platform for **subscription churn prediction**. Upload datasets, train XGBoost models, manage a model registry with staged promotion, serve predictions via API, and monitor latency + data drift — all from one dashboard.

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Frontend   │────▶│   Backend    │────▶│  PostgreSQL  │
│  Next.js 14  │     │   FastAPI    │     │   + MLflow   │
│  React + TS  │     │  Python 3.11 │     │              │
└──────────────┘     └──────┬───────┘     └──────────────┘
                           │
                    ┌──────┴───────┐
                    │  ML Pipeline │
                    │  XGBoost     │
                    │  scikit-learn│
                    └──────────────┘
```

**Stack**: FastAPI · PostgreSQL · MLflow · XGBoost · scikit-learn · Next.js 14 · Tailwind CSS · Docker Compose

## Features

- **Dataset versioning** — Upload CSV, auto-schema detection, column stats, SHA-256 content hashing, immutable snapshots
- **Experiment tracking** — Train XGBoost models with configurable hyperparameters, MLflow integration, metric comparison
- **Model registry** — Stage models through development → staging → production with audit trail and one-click rollback
- **Prediction API** — REST endpoint serving the current production model with latency tracking
- **Monitoring** — Latency percentiles (p50/p95/p99), data drift via PSI, prediction volume, churn rate trends

## Quick Start

### With Docker Compose (recommended)

```bash
docker compose up --build
```

Services:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MLflow UI**: http://localhost:5001

### Seed with demo data

Once the backend is running:

```bash
cd backend
pip install httpx
python -m seed.seed_data
```

This downloads the [Telco Customer Churn](https://github.com/IBM/telco-customer-churn-on-icp4d) dataset, trains a model, and promotes it to production.

### Local development (without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Start Postgres and Redis (via Docker or local install)
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/datasets/` | Upload CSV dataset |
| GET | `/api/datasets/` | List dataset versions |
| POST | `/api/training/` | Start training run |
| GET | `/api/training/` | List training runs |
| POST | `/api/registry/register` | Register trained model |
| PUT | `/api/registry/{id}/stage` | Promote/demote model stage |
| POST | `/api/registry/rollback/{name}` | Rollback to previous production model |
| POST | `/api/predict/` | Single prediction |
| POST | `/api/predict/batch` | Batch predictions |
| GET | `/api/monitoring/dashboard` | Full monitoring dashboard |
| GET | `/api/monitoring/latency` | Latency percentiles |
| GET | `/api/monitoring/drift` | Feature drift reports (PSI) |

Full interactive docs at `/docs` (Swagger UI).

## Evaluation & Metrics

Each training run computes:
- **ROC-AUC**, **PR-AUC** — threshold-independent ranking quality
- **Accuracy**, **Precision**, **Recall**, **F1** — classification performance on the churn class
- **Confusion matrix** — error breakdown
- **Feature importance** — XGBoost gain-based ranking

Monitoring computes:
- **Population Stability Index (PSI)** per numeric feature vs. training reference
- **Latency p50/p95/p99** over configurable time windows
- **Error rate** and **prediction volume** trends

## Limitations & Honest Notes

- Drift detection synthesizes reference distributions from stored summary stats (mean/std) since we don't persist the full training feature distributions. This is an approximation.
- Training runs synchronously (no background workers in v1). Large datasets will block the request.
- Auth is not implemented — this is a portfolio demo, not a production SaaS.
- The MLflow integration is best-effort: if MLflow is down, training still succeeds and logs a warning.

## License

MIT
