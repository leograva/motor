import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Float, JSON, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID
import enum
from src.database.database import Base


class ChangeStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    manual_review = "manual_review"


class ChangeType(str, enum.Enum):
    deploy = "deploy"
    rollback = "rollback"
    config = "config"
    infra = "infra"
    hotfix = "hotfix"


class ChangeRequest(Base):
    __tablename__ = "change_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=True)
    change_type: Mapped[ChangeType] = mapped_column(
        SAEnum(ChangeType, name="change_type_enum"), nullable=False
    )
    environment: Mapped[str] = mapped_column(String(50), nullable=False)
    requester: Mapped[str] = mapped_column(String(100), nullable=False)
    service_name: Mapped[str] = mapped_column(String(100), nullable=False)

    # Rule engine verdict
    rules_passed: Mapped[bool] = mapped_column(nullable=True)
    rules_details: Mapped[dict] = mapped_column(JSON, nullable=True)

    # ML verdict
    ml_score: Mapped[float] = mapped_column(Float, nullable=True)
    ml_approved: Mapped[bool] = mapped_column(nullable=True)
    ml_explanation: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Final status
    status: Mapped[ChangeStatus] = mapped_column(
        SAEnum(ChangeStatus, name="change_status_enum"),
        nullable=False,
        default=ChangeStatus.pending,
    )
    rejection_reason: Mapped[str] = mapped_column(String(1000), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )
