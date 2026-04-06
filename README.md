# Model Ops Lab

## What this is

**Model Ops Lab** is a small, end-to-end **MLOps demo** for **customer churn**: a web app plus API that lets you take tabular customer data (CSV), train an XGBoost model with experiment tracking, move versions through a model registry, serve churn predictions, and inspect monitoring signals (latency, drift, volume). It is built for learning and demos — FastAPI, PostgreSQL, MLflow, XGBoost, and a Next.js UI — with Docker Compose or a lighter “Postgres + native app” setup.

## The problem it solves

**Business problem.** For subscription businesses, **churn is expensive**: replacing a customer often costs **5–25x** more than keeping one. Teams usually learn someone left **after** the fact, even though the signals (contract, tenure, charges, services, billing) already exist in the data.

**Technical problem.** A notebook model is not an operational system. Production needs **versioned training data**, **reproducible experiments**, **safe promotion** of model versions, a **stable prediction surface** (API/UI), and **visibility** when data or latency drifts. Model Ops Lab shows that full path in one repo so you can explain the lifecycle without hand-waving.

## How it works (step by step)

Nothing runs “for you” in the background: you walk the pipeline in order so the story is obvious (especially when demoing).

1. **Register a dataset** — On **Datasets**, upload your own CSV or click **Load sample (Telco)**. That registers a versioned snapshot (schema, stats, hash). The bundled file is the [IBM Telco Customer Churn](https://github.com/IBM/telco-customer-churn-on-icp4d) CSV in `backend/sample_data/` (~7k rows).
2. **Train** — On **Experiments**, start a training run for that dataset. The backend fits an XGBoost pipeline, records metrics, and can log to MLflow.
3. **Register the model** — From the training run, register an artifact in the **registry** with a name and stage (e.g. staging).
4. **Promote to production** — Move a registered version to **production** when you are ready; rollback is supported if you need to revert.
5. **Predict** — The **playground** and **`POST /api/predict`** use whichever model is in **production**. You can try arbitrary customer-shaped inputs consistent with your training columns — the point of the demo is: *the model you trained on your (or the sample) data is what serves predictions*.
6. **Monitor (optional)** — The **monitoring** views show latency, drift (PSI-style summaries), and traffic trends. With little real traffic, run `make load` to synthesize prediction records so charts are easier to show.

**Run it:** use **Docker Compose** when you have enough RAM, or **Postgres (and Redis if needed) in Docker + native backend/frontend** on smaller machines — see [Quick Start](#quick-start).

## Who this is for

- **ML engineers** and **data scientists** who want a concrete reference for dataset → train → register → serve → monitor
- **Engineering leaders** comparing a self-hosted, lightweight stack to managed platforms (SageMaker, Vertex, Databricks)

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
- **Bundled sample dataset** — One-click **Load sample (Telco)** registers the IBM Telco CSV from `backend/sample_data/` (no silent training; you choose when to train and promote)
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

Follow **[How it works (step by step)](#how-it-works-step-by-step)** in the UI after services are up. For monitoring charts without real traffic, optionally run `make load` to synthesize prediction records.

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
| POST | `/api/datasets/load-sample` | Register bundled Telco Customer Churn CSV |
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
| GET | `/api/health` | Liveness: `status` and process `uptime_seconds` (no database) |
| GET | `/api/monitoring/health` | Production model name/version and total prediction count (uses database) |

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
│   │   ├── synthetic_predictions.py
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routers/             # API route handlers
│   │   ├── services/            # Business logic layer
│   │   └── ml/                  # ML pipeline (preprocessing, trainer, evaluator, drift, search)
│   ├── tests/                   # pytest test suite
│   ├── sample_data/             # Bundled Telco CSV (IBM; load via API or UI)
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
