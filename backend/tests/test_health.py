# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/tests/test_health.py

Integration test for the /health diagnostic endpoint using pytest and httpx.
"""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_check() -> None:
    """Ensure GET /health returns 200 OK and expected status payload."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "1.0.0"
    assert "environment" in data
