from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.monitoring import (
    DriftReport,
    HealthResponse,
    LatencyStats,
    MonitoringDashboard,
)
from app.services import monitoring_service

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request, db: Session = Depends(get_db)):
    info = monitoring_service.get_health_info(db)
    uptime = request.app.state.get_uptime()
    return HealthResponse(
        status=info["status"],
        production_model=info["production_model"],
        production_model_version=info["production_model_version"],
        total_predictions=info["total_predictions"],
        uptime_seconds=round(uptime, 1),
    )


@router.get("/latency", response_model=LatencyStats)
def latency_stats(
    hours: int = Query(24, ge=1),
    db: Session = Depends(get_db),
):
    return monitoring_service.get_latency_stats(db, hours=hours)


@router.get("/drift", response_model=list[DriftReport])
def drift_reports(db: Session = Depends(get_db)):
    return monitoring_service.get_drift_reports(db)


@router.get("/dashboard", response_model=MonitoringDashboard)
def dashboard(
    hours: int = Query(24, ge=1),
    db: Session = Depends(get_db),
):
    latency = monitoring_service.get_latency_stats(db, hours=hours)
    drift = monitoring_service.get_drift_reports(db)
    volume = monitoring_service.get_prediction_volume(db, hours=hours)
    churn_trend = monitoring_service.get_churn_rate_trend(db, hours=hours)

    return MonitoringDashboard(
        latency=latency,
        drift_reports=drift,
        prediction_volume=volume,
        churn_rate_trend=churn_trend,
    )


@router.get("/predictions", response_model=list[dict])
def recent_predictions(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    logs = monitoring_service.get_recent_predictions(db, limit=limit, offset=offset)
    return [
        {
            "id": str(log.id),
            "model_id": str(log.model_id),
            "model_version": log.model_version,
            "input_data": log.input_data,
            "prediction": log.prediction,
            "probability": log.probability,
            "latency_ms": log.latency_ms,
            "status": log.status,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
