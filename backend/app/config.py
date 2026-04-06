from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Model Ops Lab"
    DATABASE_URL: str = "postgresql://modelops:modelops@localhost:5432/modelops"
    MLFLOW_TRACKING_URI: str = "http://localhost:5001"
    UPLOAD_DIR: str = "data/uploads"
    MODEL_ARTIFACT_DIR: str = "data/models"
    REDIS_URL: str = "redis://localhost:6379/0"
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
