# Model Ops Lab

An end-to-end MLOps platform that predicts which customers are about to cancel their subscriptions — and gives teams the tools to act on it before they leave.

## The Problem

Customer churn is the single biggest revenue leak for subscription businesses. Acquiring a new customer costs **5–25x more** than retaining an existing one, yet most companies only find out a customer has left *after* they're gone. The data to predict it — billing history, contract type, service usage, support interactions — already exists, but turning that data into a reliable, monitored prediction system is where most teams stall.

Data scientists can build a churn model in a notebook. The hard part is everything else: versioning the training data, tracking experiments, promoting models safely, serving predictions at low latency, and catching when the model starts degrading in production. That's the gap between a proof-of-concept and a system a business can actually rely on.

## What This Does

Model Ops Lab is a **full MLOps platform** that covers the entire lifecycle — from raw CSV to production predictions with live monitoring:

1. **Upload & version datasets** — Immutable snapshots with auto-detected schemas and column statistics
2. **Train models with experiment tracking** — XGBoost classifiers with hyperparameter search (grid/random), logged to MLflow
3. **Manage model promotion** — Registry with staged rollout (development → staging → production), audit trail, one-click rollback
4. **Serve predictions via API** — REST endpoint that returns churn probability for any customer profile, with latency tracking
5. **Monitor in production** — Data drift detection (PSI), latency percentiles, prediction volume, churn rate trends

## Who This Is For

- **ML engineers** building internal tooling for data science teams at subscription companies (SaaS, telecom, media, fintech)
- **Data science teams** who need to move models from Jupyter notebooks into production with proper governance
- **Engineering leaders** evaluating what a lightweight, self-hosted MLOps stack looks like before committing to Vertex AI, SageMaker, or Databricks

The platform ships with the [Telco Customer Churn](https://github.com/IBM/telco-customer-churn-on-icp4d) dataset (~7,000 customers from a real telecom provider) and auto-seeds on startup so you can explore the full workflow immediately. You can run everything with **Docker Compose** (best on a machine with enough RAM) or use **Postgres/Redis in Docker + native backend/frontend** if you are memory-constrained (see [Quick Start](#quick-start)).

## How It Helps

| Without Model Ops Lab | With Model Ops Lab |
|---|---|
| Model lives in a notebook — no one knows which version is running | Every model version is registered with metrics, lineage, and promotion history |
| Retraining overwrites the old model with no way back | One-click rollback to any previous production model |
| No idea if predictions are still accurate after 3 months | PSI drift detection flags when incoming data diverges from training data |
| Customer churns, team finds out from a billing report | API returns churn probability in real-time — team can intervene while there's still time |
| "It works on my machine" | Docker Compose for full stack, or Postgres/Redis + native app on low-RAM laptops; CI in GitHub Actions |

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

### Option A — Full stack with Docker Compose

**Yes, this still works** on any machine where Docker has enough resources. The `Dockerfile`s, `docker-compose.yml`, and `make docker` target are unchanged; the project also supports a **local hybrid** below mainly so laptops with **~8 GB RAM** can develop without building all images at once.

**Docker Desktop resources (important):** Building and running **frontend + backend + Postgres + Redis + MLflow** together needs substantial memory. As a rough guide:

- **12–16 GB+ system RAM**, Docker allocated **6 GB+** — comfortable for `make docker` and day-to-day use.
- **8 GB RAM** — `docker compose build` often hangs or the OS kills processes; use [Option B](#option-b--local-hybrid-postgresredis--native-app) instead, or raise Docker’s memory limit as high as your machine allows and build when nothing else is running.

```bash
make docker
```

Services:

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MLflow UI**: http://localhost:5001

The backend auto-seeds on first startup: downloads the Telco Customer Churn dataset, trains a model, promotes it to production, and generates ~200 synthetic predictions for the monitoring dashboard.

Repository `.dockerignore` files keep build contexts small; the frontend image sets `NODE_OPTIONS` for the production build. If the frontend build fails with font or network errors inside Docker, those issues are already addressed in the current `Dockerfile` / `layout.tsx`.

### Option B — Local hybrid (Postgres/Redis + native app)

Use this when you want the real stack but **avoid heavy Docker builds** (typical on 8 GB MacBooks):

1. **Start only Postgres and Redis** (small images, no project build):

   ```bash
   docker run -d --name mol-postgres -p 5432:5432 \
     -e POSTGRES_DB=modelopslab -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres \
     postgres:15-alpine

   docker run -d --name mol-redis -p 6379:6379 redis:7-alpine
   ```

2. **Configure the backend** — in `backend/.env`, set:

   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/modelopslab
   ```

   (`REDIS_URL` can stay `redis://localhost:6379/0` if you use Redis-backed features.)

3. **Run the API from the `backend/` directory** (so imports and data paths resolve correctly):

   ```bash
   cd backend && source .venv/bin/activate   # after make setup or pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```

4. **Run the frontend:**

   ```bash
   cd frontend && npm run dev
   ```

5. Open **http://localhost:3000**. Ensure Docker Desktop is running so the `mol-postgres` / `mol-redis` containers are up.

### Option C — `make dev` (same as hybrid, scripted)

After Postgres and Redis are running and `.env` matches your database URL:

```bash
make setup   # Install backend + frontend dependencies
make dev     # Backend :8000 + frontend :3000 (from repo root)
```

Or individually:

```bash
make backend   # Backend only
make frontend  # Frontend only
```

### macOS: XGBoost requires OpenMP (`libomp`)

If training fails with an error about **`libxgboost.dylib`** / **`libomp.dylib`** / **`Library not loaded`**, install OpenMP once:

```bash
brew install libomp
```

Then restart the backend. Inside **Docker**, the Linux image already includes what XGBoost needs; this applies to **native Python on macOS** (Option B/C).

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

## Design Decisions & Trade-offs

These are intentional scoping decisions, not oversights — each one has a clear path to production if needed:

| Decision | Why | Production path |
|----------|-----|-----------------|
| **Synchronous training** | Keeps the architecture simple and debuggable for a single-user platform | Add Celery workers + Redis task queue for async training with progress callbacks |
| **Approximate drift detection** | PSI computed from stored summary stats (mean/std) rather than full training distributions | Persist reference distributions at training time for exact PSI computation |
| **No authentication** | This is a portfolio demo, not a multi-tenant SaaS | Add OAuth2/JWT middleware — FastAPI has first-class support |
| **Best-effort MLflow** | Training should never fail because a tracking server is down | Add retry logic and local fallback logging |
| **Single model type** | XGBoost is the right default for tabular churn data | Abstract the trainer interface to support LightGBM, CatBoost, or sklearn models |

## License

MIT
