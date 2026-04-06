from datetime import datetime

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    production_model: str | None = None
    production_model_version: int | None = None
    total_predictions: int = 0
    uptime_seconds: float = 0


class LatencyStats(BaseModel):
    p50_ms: float
    p95_ms: float
    p99_ms: float
    mean_ms: float
    total_requests: int
    error_rate: float
    window_start: datetime
    window_end: datetime


class DriftReport(BaseModel):
    feature_name: str
    psi_value: float
    drift_detected: bool
    reference_mean: float | None = None
    current_mean: float | None = None
    reference_std: float | None = None
    current_std: float | None = None


class MonitoringDashboard(BaseModel):
    latency: LatencyStats
    drift_reports: list[DriftReport]
    prediction_volume: list[dict]
    churn_rate_trend: list[dict]
