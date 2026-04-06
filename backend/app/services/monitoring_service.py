from datetime import datetime, timedelta, timezone

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ml.preprocessing import DATASET_COLUMN_TO_API_FIELD
from app.models.dataset import DatasetVersion
from app.models.model_registry import RegisteredModel
from app.models.prediction_log import PredictionLog
from app.models.training_run import TrainingRun
from app.schemas.monitoring import DriftReport, LatencyStats
from app.services import registry_service


def get_health_info(db: Session) -> dict:
    prod_model = registry_service.resolve_serving_production_model(db)
    total_predictions = db.query(func.count(PredictionLog.id)).scalar() or 0

    return {
        "status": "healthy",
        "production_model": prod_model.name if prod_model else None,
        "production_model_version": prod_model.version if prod_model else None,
        "total_predictions": total_predictions,
    }


def get_latency_stats(db: Session, hours: int = 24) -> LatencyStats:
    window_end = datetime.now(timezone.utc)
    window_start = window_end - timedelta(hours=hours)

    logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.created_at >= window_start)
        .all()
    )

    if not logs:
        return LatencyStats(
            p50_ms=0, p95_ms=0, p99_ms=0, mean_ms=0,
            total_requests=0, error_rate=0,
            window_start=window_start, window_end=window_end,
        )

    latencies = np.array([log.latency_ms for log in logs])
    error_count = sum(1 for log in logs if log.status == "error")

    return LatencyStats(
        p50_ms=round(float(np.percentile(latencies, 50)), 2),
        p95_ms=round(float(np.percentile(latencies, 95)), 2),
        p99_ms=round(float(np.percentile(latencies, 99)), 2),
        mean_ms=round(float(np.mean(latencies)), 2),
        total_requests=len(logs),
        error_rate=round(error_count / len(logs), 4) if logs else 0,
        window_start=window_start,
        window_end=window_end,
    )


def _compute_psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    """Population Stability Index between reference and current distributions."""
    eps = 1e-4
    bins = max(2, min(bins, len(current)))
    breakpoints = np.linspace(
        min(reference.min(), current.min()),
        max(reference.max(), current.max()),
        bins + 1,
    )
    ref_counts = np.histogram(reference, bins=breakpoints)[0].astype(float)
    cur_counts = np.histogram(current, bins=breakpoints)[0].astype(float)

    ref_pct = ref_counts / ref_counts.sum() + eps
    cur_pct = cur_counts / cur_counts.sum() + eps

    psi = np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct))
    return round(float(psi), 6)


def get_drift_reports(db: Session) -> list[DriftReport]:
    prod_model = registry_service.resolve_serving_production_model(db)
    if not prod_model:
        return []

    training_run = (
        db.query(TrainingRun)
        .filter(TrainingRun.id == prod_model.training_run_id)
        .first()
    )
    if not training_run:
        return []

    dataset = (
        db.query(DatasetVersion)
        .filter(DatasetVersion.id == training_run.dataset_version_id)
        .first()
    )
    if not dataset or not dataset.column_stats:
        return []

    recent_logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.model_id == prod_model.id)
        .order_by(PredictionLog.created_at.desc())
        .limit(500)
        .all()
    )
    if not recent_logs:
        return []

    reports = []
    ref_stats = dataset.column_stats

    numeric_features = [
        feat for feat, stats in ref_stats.items()
        if "mean" in stats and stats["mean"] is not None
    ]

    for feature in numeric_features:
        current_values = []
        api_field = DATASET_COLUMN_TO_API_FIELD.get(feature, feature)
        for log in recent_logs:
            val = log.input_data.get(api_field)
            if val is None:
                val = log.input_data.get(feature)
            if val is not None:
                try:
                    current_values.append(float(val))
                except (ValueError, TypeError):
                    continue

        n = len(current_values)
        if n < 2:
            continue

        current_arr = np.array(current_values)
        ref_mean = ref_stats[feature]["mean"]
        ref_std = ref_stats[feature]["std"]

        if ref_std is None or ref_std == 0:
            continue

        reference_arr = np.random.normal(ref_mean, ref_std, size=len(current_values))
        n_bins = min(10, max(2, n))
        psi = _compute_psi(reference_arr, current_arr, bins=n_bins)

        reports.append(DriftReport(
            feature_name=feature,
            psi_value=psi,
            drift_detected=psi > 0.2,
            reference_mean=ref_mean,
            current_mean=round(float(current_arr.mean()), 4),
            reference_std=ref_std,
            current_std=round(float(current_arr.std()), 4),
        ))

    return reports


def get_prediction_volume(db: Session, hours: int = 24) -> list[dict]:
    window_start = datetime.now(timezone.utc) - timedelta(hours=hours)

    logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.created_at >= window_start)
        .all()
    )

    hourly: dict[str, int] = {}
    for log in logs:
        hour_key = log.created_at.strftime("%Y-%m-%d %H:00")
        hourly[hour_key] = hourly.get(hour_key, 0) + 1

    return [{"hour": k, "count": v} for k, v in sorted(hourly.items())]


def get_churn_rate_trend(db: Session, hours: int = 24) -> list[dict]:
    window_start = datetime.now(timezone.utc) - timedelta(hours=hours)

    logs = (
        db.query(PredictionLog)
        .filter(PredictionLog.created_at >= window_start, PredictionLog.status == "success")
        .all()
    )

    hourly_churn: dict[str, list[float]] = {}
    for log in logs:
        hour_key = log.created_at.strftime("%Y-%m-%d %H:00")
        hourly_churn.setdefault(hour_key, []).append(log.prediction)

    return [
        {
            "hour": k,
            "churn_rate": round(sum(v) / len(v), 4) if v else 0,
            "total": len(v),
        }
        for k, v in sorted(hourly_churn.items())
    ]


def get_recent_predictions(
    db: Session, limit: int = 50, offset: int = 0
) -> list[PredictionLog]:
    return (
        db.query(PredictionLog)
        .order_by(PredictionLog.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
