import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.config import settings
from app.database import SessionLocal, init_db
from app.routers import datasets, training, registry, predict, monitoring

logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    description="End-to-end MLOps platform for churn prediction",
    version="1.0.0",
)

# Relaxed CORS (default): any origin, no credentials — matches this API (no cookie auth).
_origins = settings.cors_allow_origins_effective()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=settings.CORS_CREDENTIALS and "*" not in _origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

START_TIME = time.time()


def get_uptime() -> float:
    return time.time() - START_TIME


app.state.get_uptime = get_uptime

app.include_router(datasets.router, prefix="/api/datasets", tags=["Datasets"])
app.include_router(training.router, prefix="/api/training", tags=["Training"])
app.include_router(registry.router, prefix="/api/registry", tags=["Model Registry"])
app.include_router(predict.router, prefix="/api/predict", tags=["Predictions"])
app.include_router(monitoring.router, prefix="/api/monitoring", tags=["Monitoring"])


@app.exception_handler(OperationalError)
async def database_unavailable_handler(request: Request, exc: OperationalError):
    """Postgres down or wrong credentials — return 503 instead of opaque 500."""
    logger.warning("Database operational error on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Cannot reach PostgreSQL. Start the database (e.g. "
                "`docker start mol-postgres` or `make docker`) and ensure "
                "`DATABASE_URL` in backend/.env matches your container."
            ),
        },
    )


@app.on_event("startup")
def on_startup():
    init_db()

    from app.auto_seed import auto_seed_if_empty

    db = SessionLocal()
    try:
        auto_seed_if_empty(db)
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "healthy", "uptime_seconds": round(get_uptime(), 1)}
