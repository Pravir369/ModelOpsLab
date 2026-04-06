# Model Ops Lab

End-to-end MLOps platform for **subscription churn prediction**. Upload datasets, train XGBoost models with hyperparameter search, manage a model registry with staged promotion, serve predictions via API, and monitor latency + data drift — all from one dashboard.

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

**Stack**: FastAPI · PostgreSQL · MLflow · XGBoost · scikit-learn · Next.js 14 · Tailwind CSS · Docker Compose · GitHub Actions CI

## Features

### Core MLOps Lifecycle

- **Dataset versioning** — Upload CSV, auto-schema detection, column stats, SHA-256 content hashing, immutable snapshots
- **Experiment tracking** — Train XGBoost models with configurable hyperparameters, MLflow integration, metric comparison
- **Hyperparameter search** — Grid and random search across parameter spaces with ranked results and auto-selection of best configuration
- **Model registry** — Stage models through development → staging → production with audit trail and one-click rollback
- **Prediction API** — REST endpoint serving the current production model with latency tracking
- **Monitoring** — Latency percentiles (p50/p95/p99), data drift via PSI, prediction volume, churn rate trends

### Developer Experience

- **Prediction playground** — Interactive UI to configure customer profiles (tenure, contract type, monthly charges, services) and get instant churn predictions with probability gauges
- **Auto-seed on startup** — Backend automatically downloads demo data, trains a model, promotes it to production, and generates synthetic predictions so the dashboard is populated out of the box
- **Cross-page quick actions** — Register models from the experiments page, start training from datasets, one-click promote from registry
- **Guided empty states** — Dashboard shows a setup wizard when no data exists, walking users through each step

### Quality & CI

- **Test suite** — 12 pytest modules covering preprocessing, evaluator, drift detection, dataset/training/registry services, and API integration tests
- **GitHub Actions CI** — Automated lint (ruff) + test + frontend build on every pull request
- **Load generator** — Script to generate synthetic prediction traffic for stress testing and monitoring visualization

## Quick Start

### With Docker Compose (recommended)

```bash
make docker
```

Services:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MLflow UI**: http://localhost:5001

The backend auto-seeds on first startup: downloads the Telco Customer Churn dataset, trains a model, promotes it to production, and generates ~200 synthetic predictions for the monitoring dashboard.

### Local development (without Docker)

```bash
make setup   # Install backend + frontend dependencies
make dev     # Start backend (:8000) and frontend (:3000) concurrently
```

Or individually:

```bash
make backend   # Backend only
make frontend  # Frontend only
```

### Available make targets

```
  help            Show this help
  setup           Install all dependencies (backend + frontend)
  dev             Start backend + frontend for local dev
  backend         Start backend only
  frontend        Start frontend only
  test            Run backend tests
  test-cov        Run backend tests with coverage
  lint            Lint backend code
  lint-fix        Auto-fix lint issues
  seed            Run seed script (download data, train, register, promote)
  load            Generate 200 synthetic predictions for monitoring
  docker          Build and start all services with Docker Compose
  docker-up       Start services (no rebuild)
  docker-down     Stop all services
  docker-clean    Stop services and remove volumes
  clean           Remove build artifacts and caches
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/datasets/` | Upload CSV dataset |
| GET | `/api/datasets/` | List dataset versions |
| GET | `/api/datasets/{id}` | Get dataset version details |
| POST | `/api/training/` | Start training run |
| GET | `/api/training/` | List training runs |
| GET | `/api/training/{id}` | Get training run details |
| POST | `/api/training/search` | Hyperparameter search |
| POST | `/api/registry/register` | Register trained model |
| GET | `/api/registry/` | List registered models |
| PUT | `/api/registry/{id}/stage` | Promote/demote model stage |
| POST | `/api/registry/rollback/{name}` | Rollback to previous production model |
| POST | `/api/predict/` | Single prediction |
| POST | `/api/predict/batch` | Batch predictions |
| GET | `/api/monitoring/dashboard` | Full monitoring dashboard |
| GET | `/api/monitoring/latency` | Latency percentiles |
| GET | `/api/monitoring/drift` | Feature drift reports (PSI) |
| GET | `/api/health` | Health check with uptime and model status |

Full interactive docs at `/docs` (Swagger UI).

## Testing

```bash
make test       # Run all tests
make test-cov   # Run with coverage report
make lint       # Check for lint issues
```

Tests cover:
- **Unit**: Preprocessing pipeline, model evaluation, drift detection (PSI), hyperparameter search
- **Service**: Dataset versioning, training orchestration, registry promotion/rollback
- **Integration**: Full API endpoint tests with SQLite test database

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
- **Churn rate trend** — rolling churn rate over time

## Project Structure

```
model-ops-lab/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, startup, CORS
│   │   ├── config.py            # Pydantic settings
│   │   ├── database.py          # SQLAlchemy engine + session
│   │   ├── auto_seed.py         # Auto-seed on startup
│   │   ├── synthetic_predictions.py
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routers/             # API route handlers
│   │   ├── services/            # Business logic layer
│   │   └── ml/                  # ML pipeline (preprocessing, trainer, evaluator, drift, search)
│   ├── tests/                   # pytest test suite
│   ├── scripts/                 # Load generator, utilities
│   ├── seed/                    # Manual seed script
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js pages (dashboard, datasets, experiments, registry, monitoring, playground)
│   │   ├── components/          # Shared components (Sidebar, MetricCard, StatusBadge, DataTable, Chart, Toast)
│   │   └── lib/                 # Type-safe API client
│   └── Dockerfile
├── docker-compose.yml
├── Makefile
├── .github/workflows/ci.yml
└── README.md
```

## Limitations & Honest Notes

- Drift detection synthesizes reference distributions from stored summary stats (mean/std) since we don't persist the full training feature distributions. This is an approximation.
- Training runs synchronously (no background workers in v1). Large datasets will block the request.
- Auth is not implemented — this is a portfolio demo, not a production SaaS.
- The MLflow integration is best-effort: if MLflow is down, training still succeeds and logs a warning.

## License

MIT
