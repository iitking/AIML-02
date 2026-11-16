# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/core/config.py

Application configuration loaded from environment variables / .env file.
Uses Pydantic BaseSettings for validation and type coercion.
"""

from __future__ import annotations

import functools
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object.  All fields can be overridden via env vars."""

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = (
        "postgresql+asyncpg://medimg:medimg@localhost:5432/medimg"
    )

    # ── Cache / Broker ────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Security ──────────────────────────────────────────────────────────────
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_A_LONG_RANDOM_SECRET"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Orthanc DICOM server ──────────────────────────────────────────────────
    ORTHANC_URL: str = "http://localhost:8042"
    ORTHANC_USERNAME: str = "orthanc"
    ORTHANC_PASSWORD: str = "orthanc"

    # ── ML / model paths ──────────────────────────────────────────────────────
    ML_DEVICE: str = "cpu"
    ML_MODEL_DIR: str = "ml/weights"
    CLASSIFIER_WEIGHTS: str = "ml/weights/classifier.pth"
    SEGMENTER_WEIGHTS: str = "ml/weights/segmenter.pth"
    GRADCAM_LAYER: str = "features.denseblock4"

    # ── App ───────────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] | str = ["http://localhost:3000", "http://localhost:5173"]

    # ── Pydantic-settings config ──────────────────────────────────────────────
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("ALLOWED_ORIGINS", mode="after")
    @classmethod
    def _parse_origins(cls, v: object) -> List[str]:
        """Accept comma-separated string or a JSON-style list."""
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                import json
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return list(v)  # type: ignore[arg-type]


@functools.lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()
