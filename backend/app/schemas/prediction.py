from pydantic import BaseModel


class PredictionInput(BaseModel):
    gender: str = "Female"
    senior_citizen: int = 0
    partner: str = "Yes"
    dependents: str = "No"
    tenure: int = 1
    phone_service: str = "No"
    multiple_lines: str = "No phone service"
    internet_service: str = "DSL"
    online_security: str = "No"
    online_backup: str = "Yes"
    device_protection: str = "No"
    tech_support: str = "No"
    streaming_tv: str = "No"
    streaming_movies: str = "No"
    contract: str = "Month-to-month"
    paperless_billing: str = "Yes"
    payment_method: str = "Electronic check"
    monthly_charges: float = 29.85
    total_charges: float = 29.85


class PredictionResponse(BaseModel):
    prediction: int
    churn_probability: float
    model_name: str
    model_version: int
    latency_ms: float


class BatchPredictionInput(BaseModel):
    records: list[PredictionInput]


class BatchPredictionResponse(BaseModel):
    predictions: list[PredictionResponse]
    total_records: int
    model_name: str
    model_version: int
