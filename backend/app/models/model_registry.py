import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class RegisteredModel(Base):
    __tablename__ = "registered_models"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    training_run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[int] = mapped_column(default=1)
    stage: Mapped[str] = mapped_column(String(20), default="development")  # development | staging | production | archived
    artifact_path: Mapped[str] = mapped_column(String(500), nullable=False)
    metrics_snapshot: Mapped[dict] = mapped_column(JSONB, default=dict)
    promoted_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    promotion_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    feature_columns: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    preprocessing_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    promoted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
