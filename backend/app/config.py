from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Model Ops Lab"
    DATABASE_URL: str = "postgresql://modelops:modelops@localhost:5432/modelops"
    MLFLOW_TRACKING_URI: str = "http://localhost:5001"
    UPLOAD_DIR: str = "data/uploads"
    MODEL_ARTIFACT_DIR: str = "data/models"
    REDIS_URL: str = "redis://localhost:6379/0"

    # When True (default), CORS allows any origin and credentials are off — fixes
    # preflight 400s from [::1], mixed localhost/127.0.0.1, etc. Set False and set
    # CORS_ORIGINS for a locked-down deployment with cookies.
    CORS_RELAXED: bool = True
    CORS_CREDENTIALS: bool = False
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if v is None or v == "":
            return []
        if isinstance(v, str):
            return [s.strip() for s in v.split(",") if s.strip()]
        return v

    def cors_allow_origins_effective(self) -> list[str]:
        if self.CORS_RELAXED:
            return ["*"]
        return self.CORS_ORIGINS


settings = Settings()
