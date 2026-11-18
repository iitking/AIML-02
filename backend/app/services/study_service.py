# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/services/study_service.py

Business-logic layer for DICOM study management.
"""

from __future__ import annotations

import uuid
from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import Study, StudyStatus


class StudyService:
    """Encapsulates all database operations related to Study objects."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_study(
        self,
        study_data,  # StudyCreate schema
        uploaded_by_id: uuid.UUID,
        orthanc_id: str,
    ) -> Study:
        """Persist a new Study row and return it."""
        study = Study(
            patient_id=study_data.patient_id,
            modality=study_data.modality,
            description=study_data.description,
            orthanc_study_id=orthanc_id,
            uploaded_by_id=uploaded_by_id,
            status=StudyStatus.pending,
        )
        self.db.add(study)
        await self.db.flush()  # populate study.id before returning
        await self.db.refresh(study)
        return study

    async def get_study(self, study_id: uuid.UUID) -> Optional[Study]:
        """Return the Study with *study_id* or None."""
        result = await self.db.execute(select(Study).where(Study.id == study_id))
        return result.scalars().first()

    async def list_studies(
        self,
        page: int = 1,
        size: int = 20,
        status_filter: Optional[str] = None,
    ) -> Tuple[List[Study], int]:
        """Return a paginated list of studies and the total count."""
        query = select(Study)
        count_query = select(func.count()).select_from(Study)

        if status_filter:
            try:
                st = StudyStatus(status_filter)
                query = query.where(Study.status == st)
                count_query = count_query.where(Study.status == st)
            except ValueError:
                pass  # ignore invalid filter values

        total_result = await self.db.execute(count_query)
        total: int = total_result.scalar_one()

        offset = (page - 1) * size
        query = query.order_by(Study.created_at.desc()).offset(offset).limit(size)
        studies_result = await self.db.execute(query)
        studies = list(studies_result.scalars().all())

        return studies, total

    async def update_status(
        self, study_id: uuid.UUID, new_status: StudyStatus
    ) -> None:
        """Update the status field of a study in-place."""
        study = await self.get_study(study_id)
        if study is not None:
            study.status = new_status
            await self.db.flush()

    async def delete_study(self, study_id: uuid.UUID) -> bool:
        """Delete a study by id; returns True if deleted, False if not found."""
        study = await self.get_study(study_id)
        if study is None:
            return False
        await self.db.delete(study)
        await self.db.flush()
        return True
