# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/tests/test_auth.py

Integration tests for authentication endpoints (register, login, me)
using an in-memory SQLite database and FastAPI dependency overrides.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

# In-memory async SQLite engine with StaticPool so all connections share the same memory DB
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


@pytest_asyncio.fixture(autouse=True)
async def setup_test_db():
    """Create all tables before each test and drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db():
    """Dependency override providing an isolated test session."""
    async with TestingSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@pytest.fixture(autouse=True)
def override_db_dependency():
    """Wire up the dependency override on the FastAPI app."""
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)


@pytest.mark.asyncio
async def test_register_and_login_flow():
    """Verify first user registration (becomes admin) and subsequent login."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Register first user (should automatically be assigned 'admin' role)
        register_payload = {
            "email": "dr.smith@hospital.org",
            "password": "SecurePassword123!",
            "full_name": "Dr. Alice Smith",
            "role": "radiologist",
        }
        reg_resp = await client.post("/api/v1/auth/register", json=register_payload)
        assert reg_resp.status_code == 201, reg_resp.text
        user_data = reg_resp.json()
        assert user_data["email"] == "dr.smith@hospital.org"
        assert user_data["role"] == "admin"  # First user gets admin role
        assert user_data["is_active"] is True
        assert "id" in user_data

        # 2. Login with valid credentials
        login_payload = {
            "email": "dr.smith@hospital.org",
            "password": "SecurePassword123!",
        }
        login_resp = await client.post("/api/v1/auth/login", json=login_payload)
        assert login_resp.status_code == 200, login_resp.text
        token_data = login_resp.json()
        assert "access_token" in token_data
        assert token_data["token_type"] == "bearer"
        token = token_data["access_token"]

        # 3. Access protected /auth/me endpoint
        me_resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == "dr.smith@hospital.org"

        # 4. Attempt login with incorrect password
        bad_login = {
            "email": "dr.smith@hospital.org",
            "password": "WrongPassword!",
        }
        bad_resp = await client.post("/api/v1/auth/login", json=bad_login)
        assert bad_resp.status_code == 401
