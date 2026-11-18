# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/api/auth.py

Authentication endpoints: register, login (token issuance), and /me.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.db_models import User, UserRole
from app.schemas.schemas import Token, UserCreate, UserLogin, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    payload: UserCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """
    Create a new user account.

    * The **first user** registered automatically becomes an admin.
    * Subsequent registrations require the caller to be an authenticated admin.
    """
    # Count existing users to decide if this is the bootstrap admin
    count_result = await db.execute(select(func.count()).select_from(User))
    user_count: int = count_result.scalar_one()

    if user_count > 0:
        # Require admin auth for subsequent registrations
        from app.core.security import oauth2_scheme, verify_token  # noqa: PLC0415

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Admin authentication required to register users",
            )
        token = auth_header.split(" ", 1)[1]
        token_payload = verify_token(token)
        if token_payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
        email_from_token: str = token_payload.get("sub", "")
        caller_result = await db.execute(
            select(User).where(User.email == email_from_token)
        )
        caller = caller_result.scalars().first()
        if caller is None or caller.role != UserRole.admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only admins can register new users",
            )

    # Duplicate e-mail check
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalars().first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Determine role
    if user_count == 0:
        role = UserRole.admin
    else:
        try:
            role = UserRole(payload.role)
        except ValueError:
            role = UserRole.viewer

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=role,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return UserRead.model_validate(user)


@router.post(
    "/login",
    response_model=Token,
    summary="Obtain a JWT access token",
)
async def login(
    payload: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> Token:
    """Authenticate with email + password and receive a Bearer token."""
    result = await db.execute(select(User).where(User.email == payload.email))
    user: User | None = result.scalars().first()

    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    token = create_access_token(data={"sub": user.email})
    return Token(access_token=token, token_type="bearer")


@router.get(
    "/me",
    response_model=UserRead,
    summary="Get current authenticated user",
)
async def me(current_user: User = Depends(get_current_user)) -> UserRead:
    """Return profile of the authenticated caller."""
    return UserRead.model_validate(current_user)
