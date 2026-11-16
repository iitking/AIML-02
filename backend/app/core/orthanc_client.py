# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/core/orthanc_client.py

Async HTTP client wrapper for the Orthanc DICOM server REST API.
"""

from __future__ import annotations

from typing import AsyncGenerator, List

import httpx
from fastapi import Depends

from app.core.config import get_settings

settings = get_settings()


class OrthancClient:
    """Thin async wrapper around the Orthanc REST API."""

    def __init__(self, base_url: str, username: str, password: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._auth = (username, password)
        self._client: httpx.AsyncClient | None = None

    # ── Lifecycle ──────────────────────────────────────────────────────────────
    async def __aenter__(self) -> "OrthancClient":
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            auth=self._auth,
            timeout=60.0,
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @property
    def _http(self) -> httpx.AsyncClient:
        if self._client is None:  # pragma: no cover
            raise RuntimeError(
                "OrthancClient must be used as an async context manager "
                "or via the FastAPI dependency."
            )
        return self._client

    # ── Studies ────────────────────────────────────────────────────────────────
    async def list_studies(self) -> List[dict]:
        """Return a list of study metadata dicts."""
        resp = await self._http.get("/studies?expand")
        resp.raise_for_status()
        return resp.json()

    async def get_study(self, study_id: str) -> dict:
        """Return metadata for a single study."""
        resp = await self._http.get(f"/studies/{study_id}")
        resp.raise_for_status()
        return resp.json()

    # ── Series ─────────────────────────────────────────────────────────────────
    async def get_series(self, series_id: str) -> dict:
        """Return metadata for a single series."""
        resp = await self._http.get(f"/series/{series_id}")
        resp.raise_for_status()
        return resp.json()

    # ── Instances (raw DICOM files) ────────────────────────────────────────────
    async def download_instance(self, instance_id: str) -> bytes:
        """Download and return raw DICOM bytes for an instance."""
        resp = await self._http.get(f"/instances/{instance_id}/file")
        resp.raise_for_status()
        return resp.content

    # ── Upload ─────────────────────────────────────────────────────────────────
    async def upload_dicom(self, dicom_bytes: bytes) -> dict:
        """
        Upload a DICOM file to Orthanc.

        Returns the JSON response from POST /instances which contains the
        ``ID`` (instance UUID) and ``ParentStudy`` fields.
        """
        resp = await self._http.post(
            "/instances",
            content=dicom_bytes,
            headers={"Content-Type": "application/dicom"},
        )
        resp.raise_for_status()
        return resp.json()


# ── FastAPI dependency ─────────────────────────────────────────────────────────
async def get_orthanc_client() -> AsyncGenerator[OrthancClient, None]:
    """Yield a connected OrthancClient for the duration of a request."""
    async with OrthancClient(
        base_url=settings.ORTHANC_URL,
        username=settings.ORTHANC_USERNAME,
        password=settings.ORTHANC_PASSWORD,
    ) as client:
        yield client
