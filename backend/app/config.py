from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ directory (parent of app/) — used so data paths work no matter the process cwd
BACKEND_ROOT = Path(__file__).resolve().parent.parent


def resolve_dataset_file_path(file_path: str) -> str:
    """Resolve CSV path from DB; legacy rows may store paths relative to backend/."""
    p = Path(file_path)
    if p.is_absolute():
        return str(p)
    return str((BACKEND_ROOT / p).resolve())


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

    @field_validator("UPLOAD_DIR", "MODEL_ARTIFACT_DIR", mode="after")
    @classmethod
    def absolute_data_dirs(cls, v: str) -> str:
        p = Path(v)
        if p.is_absolute():
            return str(p.resolve())
        return str((BACKEND_ROOT / p).resolve())

    def cors_allow_origins_effective(self) -> list[str]:
        if self.CORS_RELAXED:
            return ["*"]
        return self.CORS_ORIGINS


settings = Settings()
