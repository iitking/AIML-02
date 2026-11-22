# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/main.py

FastAPI application entrypoint for the AI-Assisted Medical Imaging and Diagnosis System.
Configures lifespan events, CORS, structured logging, and mounts all API routers.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, inference, reviews, studies, users
from app.core.config import get_settings
from app.schemas.schemas import HealthResponse

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for application startup and shutdown hooks."""
    logger.info(
        "Application startup",
        environment=settings.ENVIRONMENT,
        version="1.0.0",
        orthanc_url=settings.ORTHANC_URL,
    )
    if settings.ENVIRONMENT == "development":
        try:
            from app.core.database import create_tables
            await create_tables()
            logger.info("Database tables initialized successfully.")
        except Exception as e:
            logger.warning("Could not auto-create tables on startup", error=str(e))
    yield
    logger.info("Application shutdown")


app = FastAPI(
    title="AI-Assisted Medical Imaging & Diagnosis API",
    description=(
        "Backend API for DICOM study management, AI inference (DenseNet-121 / 3D U-Net), "
        "Grad-CAM visual explanation, and radiologist review workflows. "
        "FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health endpoint
@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["system"],
    summary="Health check probe",
)
async def health_check() -> HealthResponse:
    """Returns the operational status, application version, and active environment."""
    return HealthResponse(
        status="ok",
        version="1.0.0",
        environment=settings.ENVIRONMENT,
    )


# Mount API routers under API_V1_PREFIX (/api/v1)
api_prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=api_prefix)
app.include_router(studies.router, prefix=api_prefix)
app.include_router(inference.router, prefix=api_prefix)
app.include_router(reviews.router, prefix=api_prefix)
app.include_router(users.router, prefix=api_prefix)
