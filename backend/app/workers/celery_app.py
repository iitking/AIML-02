# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/workers/celery_app.py

Celery worker application and background tasks for asynchronous DICOM processing
and ML model inference.
"""

from __future__ import annotations

import asyncio
import uuid
import structlog
from celery import Celery
import httpx

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models.db_models import Study, StudyStatus
from app.services.inference_service import InferenceService
from sqlalchemy import select

logger = structlog.get_logger(__name__)
settings = get_settings()

app = Celery("medimg", broker=settings.REDIS_URL, backend=settings.REDIS_URL)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    result_expires=3600,
)


async def _async_run_inference(study_uuid: uuid.UUID, dicom_bytes: bytes) -> None:
    """Internal coroutine to execute inference within an AsyncSession context."""
    async with AsyncSessionLocal() as session:
        try:
            # 1. Update study status to processing
            res = await session.execute(select(Study).where(Study.id == study_uuid))
            study = res.scalars().first()
            if not study:
                logger.error("Study not found for inference", study_id=str(study_uuid))
                return

            study.status = StudyStatus.processing
            await session.commit()

            # 2. Run inference service
            inf_service = InferenceService(session)
            await inf_service.run_inference(study_id=study_uuid, dicom_bytes=dicom_bytes)
            await session.commit()
            logger.info("Inference completed successfully", study_id=str(study_uuid))
        except Exception as exc:
            await session.rollback()
            logger.exception("Inference failed", study_id=str(study_uuid), error=str(exc))
            # Mark study as failed
            try:
                res = await session.execute(select(Study).where(Study.id == study_uuid))
                failed_study = res.scalars().first()
                if failed_study:
                    failed_study.status = StudyStatus.failed
                    await session.commit()
            except Exception:
                pass
            raise exc


@app.task(bind=True, name="inference.run")
def run_inference_task(self, study_id: str) -> dict:
    """
    Celery background task for downloading DICOM and executing ML inference.
    """
    logger.info("Starting background inference task", task_id=self.request.id, study_id=study_id)
    study_uuid = uuid.UUID(study_id)

    # 1. Fetch study info from database synchronously / asynchronously to get orthanc_study_id
    async def _get_orthanc_id() -> str | None:
        async with AsyncSessionLocal() as session:
            res = await session.execute(select(Study.orthanc_study_id).where(Study.id == study_uuid))
            return res.scalar_one_or_none()

    orthanc_study_id = asyncio.run(_get_orthanc_id())
    if not orthanc_study_id:
        error_msg = f"Study {study_id} does not exist in database"
        logger.error(error_msg)
        return {"status": "failed", "error": error_msg}

    # 2. Download DICOM from Orthanc using sync requests
    orthanc_base = settings.ORTHANC_URL.rstrip("/")
    auth = (settings.ORTHANC_USERNAME, settings.ORTHANC_PASSWORD)
    dicom_bytes = b""

    try:
        # Get study instances list from Orthanc
        study_url = f"{orthanc_base}/studies/{orthanc_study_id}"
        resp = httpx.get(study_url, auth=auth, timeout=30.0)
        if resp.status_code == 200:
            study_data = resp.json()
            series_list = study_data.get("Series", [])
            if series_list:
                series_resp = httpx.get(f"{orthanc_base}/series/{series_list[0]}", auth=auth, timeout=30.0)
                if series_resp.status_code == 200:
                    instances = series_resp.json().get("Instances", [])
                    if instances:
                        inst_resp = httpx.get(f"{orthanc_base}/instances/{instances[0]}/file", auth=auth, timeout=60.0)
                        if inst_resp.status_code == 200:
                            dicom_bytes = inst_resp.content
    except Exception as e:
        logger.warning("Could not download DICOM from Orthanc, falling back to dummy DICOM", error=str(e))

    # 3. Execute inference coroutine
    try:
        asyncio.run(_async_run_inference(study_uuid, dicom_bytes))
        return {"status": "completed", "study_id": study_id}
    except Exception as exc:
        return {"status": "failed", "study_id": study_id, "error": str(exc)}
