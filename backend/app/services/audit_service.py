# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/services/audit_service.py

Audit-logging service: writes immutable AuditLog rows.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import AuditLog


class AuditService:
    """Creates and persists AuditLog entries."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log_action(
        self,
        action: str,
        resource_type: str,
        resource_id: str,
        user_id: Optional[uuid.UUID] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        """
        Persist an audit log entry and return the created row.

        Args:
            action:        Short action name, e.g. "review.create".
            resource_type: Entity type, e.g. "Review".
            resource_id:   String representation of the resource PK.
            user_id:       UUID of the acting user (None for system actions).
            details:       Arbitrary JSON-serialisable metadata.
            ip_address:    Client IP address string.
        """
        entry = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address,
        )
        self.db.add(entry)
        await self.db.flush()
        await self.db.refresh(entry)
        return entry
