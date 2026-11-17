# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/models/db_models.py

SQLAlchemy 2.0-style ORM models for the medical imaging platform.
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ── Enumerations ──────────────────────────────────────────────────────────────
class UserRole(str, enum.Enum):
    radiologist = "radiologist"
    admin = "admin"
    viewer = "viewer"


class StudyStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    reviewed = "reviewed"
    failed = "failed"


class ReviewDecision(str, enum.Enum):
    approved = "approved"
    rejected = "rejected"
    needs_review = "needs_review"


# ── Helper ────────────────────────────────────────────────────────────────────
def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── ORM Models ────────────────────────────────────────────────────────────────
class User(Base):
    """Platform user (radiologist, admin, or viewer)."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="userrole"), nullable=False, default=UserRole.viewer
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    # Relationships
    studies: Mapped[list["Study"]] = relationship(
        "Study", back_populates="uploaded_by", foreign_keys="[Study.uploaded_by_id]"
    )
    reviews: Mapped[list["Review"]] = relationship("Review", back_populates="reviewer")
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="user"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id!s:.8} email={self.email}>"


class Study(Base):
    """DICOM study uploaded by a user."""

    __tablename__ = "studies"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    orthanc_study_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    patient_id: Mapped[str] = mapped_column(String(255), nullable=False)
    modality: Mapped[str] = mapped_column(String(32), nullable=False)
    study_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[StudyStatus] = mapped_column(
        Enum(StudyStatus, name="studystatus"),
        nullable=False,
        default=StudyStatus.pending,
    )
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    # Relationships
    uploaded_by: Mapped["User"] = relationship(
        "User", back_populates="studies", foreign_keys=[uploaded_by_id]
    )
    inference_result: Mapped["InferenceResult | None"] = relationship(
        "InferenceResult", back_populates="study", uselist=False
    )
    review: Mapped["Review | None"] = relationship(
        "Review", back_populates="study", uselist=False
    )

    def __repr__(self) -> str:
        return f"<Study id={self.id!s:.8} orthanc={self.orthanc_study_id} status={self.status}>"


class InferenceResult(Base):
    """ML inference output for a study."""

    __tablename__ = "inference_results"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    study_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("studies.id"), unique=True, nullable=False
    )
    predictions: Mapped[dict] = mapped_column(JSON, nullable=False)
    heatmap_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    mask_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    inference_time_ms: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    # Relationships
    study: Mapped["Study"] = relationship("Study", back_populates="inference_result")

    def __repr__(self) -> str:
        return f"<InferenceResult id={self.id!s:.8} study={self.study_id!s:.8}>"


class Review(Base):
    """Radiologist review / sign-off on a study."""

    __tablename__ = "reviews"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    study_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("studies.id"), unique=True, nullable=False
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    decision: Mapped[ReviewDecision] = mapped_column(
        Enum(ReviewDecision, name="reviewdecision"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    # Relationships
    study: Mapped["Study"] = relationship("Study", back_populates="review")
    reviewer: Mapped["User"] = relationship("User", back_populates="reviews")

    def __repr__(self) -> str:
        return f"<Review id={self.id!s:.8} study={self.study_id!s:.8} decision={self.decision}>"


class AuditLog(Base):
    """Immutable audit trail entry."""

    __tablename__ = "audit_logs"

    __table_args__ = (
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(128), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(255), nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    # Relationships
    user: Mapped["User | None"] = relationship("User", back_populates="audit_logs")

    def __repr__(self) -> str:
        return (
            f"<AuditLog id={self.id!s:.8} action={self.action} "
            f"resource={self.resource_type}/{self.resource_id}>"
        )
