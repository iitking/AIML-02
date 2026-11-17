# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/schemas/schemas.py

Pydantic v2 request / response schemas for the medical imaging API.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr


# ── Shared model config ───────────────────────────────────────────────────────
class _Base(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ══════════════════════════════════════════════════════════════════════════════
# User schemas
# ══════════════════════════════════════════════════════════════════════════════
class UserCreate(_Base):
    email: EmailStr
    password: str
    full_name: str
    role: str = "viewer"


class UserRead(_Base):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class UserLogin(_Base):
    email: EmailStr
    password: str


class UserUpdate(_Base):
    role: Optional[str] = None
    is_active: Optional[bool] = None
    full_name: Optional[str] = None


# ══════════════════════════════════════════════════════════════════════════════
# Token schemas
# ══════════════════════════════════════════════════════════════════════════════
class Token(_Base):
    access_token: str
    token_type: str = "bearer"


class TokenData(_Base):
    email: Optional[str] = None


# ══════════════════════════════════════════════════════════════════════════════
# Study schemas
# ══════════════════════════════════════════════════════════════════════════════
class StudyCreate(_Base):
    patient_id: str
    modality: str
    description: Optional[str] = None


class StudyRead(_Base):
    id: uuid.UUID
    orthanc_study_id: str
    patient_id: str
    modality: str
    status: str
    description: Optional[str] = None
    created_at: datetime


class StudiesPage(_Base):
    items: List[StudyRead]
    total: int
    page: int
    size: int


# ══════════════════════════════════════════════════════════════════════════════
# Inference schemas
# ══════════════════════════════════════════════════════════════════════════════
class PredictionItem(_Base):
    label: str
    confidence: float


class InferenceResultRead(_Base):
    id: uuid.UUID
    study_id: uuid.UUID
    predictions: List[PredictionItem]
    heatmap_path: Optional[str] = None
    inference_time_ms: float
    model_version: str
    created_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Review schemas
# ══════════════════════════════════════════════════════════════════════════════
class ReviewCreate(_Base):
    decision: str
    notes: Optional[str] = None


class ReviewRead(_Base):
    id: uuid.UUID
    study_id: uuid.UUID
    reviewer_id: uuid.UUID
    decision: str
    notes: Optional[str] = None
    created_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Audit schemas
# ══════════════════════════════════════════════════════════════════════════════
class AuditLogRead(_Base):
    id: uuid.UUID
    action: str
    resource_type: str
    resource_id: str
    details: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    created_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Misc schemas
# ══════════════════════════════════════════════════════════════════════════════
class HealthResponse(_Base):
    status: str
    version: str
    environment: str
