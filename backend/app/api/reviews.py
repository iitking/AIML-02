# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/api/reviews.py

Radiologist review endpoints: create review, get review by study, update review, and list reviews.
"""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import Review, ReviewDecision, Study, User
from app.schemas.schemas import ReviewCreate, ReviewRead
from app.services.audit_service import AuditService

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.post(
    "/",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create or submit a radiologist review for a study",
)
async def create_review(
    payload: ReviewCreate,
    study_id: uuid.UUID = Query(..., description="ID of the study being reviewed"),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReviewRead:
    """Submit a diagnostic review decision and optional notes for a study."""
    # Check if study exists
    study_res = await db.execute(select(Study).where(Study.id == study_id))
    study = study_res.scalars().first()
    if study is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Study not found",
        )

    # Check if review already exists for this study
    existing_res = await db.execute(select(Review).where(Review.study_id == study_id))
    if existing_res.scalars().first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Review already exists for this study. Use PUT to update.",
        )

    try:
        decision_enum = ReviewDecision(payload.decision)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid decision '{payload.decision}'. Allowed: approved, rejected, needs_review",
        )

    review = Review(
        study_id=study_id,
        reviewer_id=current_user.id,
        decision=decision_enum,
        notes=payload.notes,
    )
    db.add(review)
    await db.flush()
    await db.refresh(review)

    # Log audit entry
    audit_svc = AuditService(db)
    client_ip = request.client.host if request and request.client else None
    await audit_svc.log_action(
        user_id=current_user.id,
        action="review.create",
        resource_type="Review",
        resource_id=str(review.id),
        details={"study_id": str(study_id), "decision": payload.decision},
        ip_address=client_ip,
    )

    return ReviewRead.model_validate(review)


@router.get(
    "/{study_id}",
    response_model=ReviewRead,
    summary="Get review for a specific study",
)
async def get_review_by_study(
    study_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ReviewRead:
    """Return the radiologist review for a given study ID."""
    res = await db.execute(select(Review).where(Review.study_id == study_id))
    review = res.scalars().first()
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found for this study",
        )
    return ReviewRead.model_validate(review)


@router.put(
    "/{review_id}",
    response_model=ReviewRead,
    summary="Update a review by review ID",
)
async def update_review(
    review_id: uuid.UUID,
    payload: ReviewCreate,
    request: Request = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReviewRead:
    """Update decision and/or notes on an existing review."""
    res = await db.execute(select(Review).where(Review.id == review_id))
    review = res.scalars().first()
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review not found",
        )

    try:
        review.decision = ReviewDecision(payload.decision)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid decision '{payload.decision}'. Allowed: approved, rejected, needs_review",
        )

    if payload.notes is not None:
        review.notes = payload.notes

    await db.flush()
    await db.refresh(review)

    # Log audit entry
    audit_svc = AuditService(db)
    client_ip = request.client.host if request and request.client else None
    await audit_svc.log_action(
        user_id=current_user.id,
        action="review.update",
        resource_type="Review",
        resource_id=str(review.id),
        details={"decision": payload.decision},
        ip_address=client_ip,
    )

    return ReviewRead.model_validate(review)


@router.get(
    "/",
    response_model=List[ReviewRead],
    summary="List all reviews with optional filtering",
)
async def list_reviews(
    decision: Optional[str] = Query(None, description="Filter by decision"),
    reviewer_id: Optional[uuid.UUID] = Query(None, description="Filter by reviewer UUID"),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> List[ReviewRead]:
    """List reviews filtered by decision or reviewer ID."""
    stmt = select(Review).order_by(Review.created_at.desc())
    if decision:
        try:
            d_enum = ReviewDecision(decision)
            stmt = stmt.where(Review.decision == d_enum)
        except ValueError:
            pass
    if reviewer_id:
        stmt = stmt.where(Review.reviewer_id == reviewer_id)

    res = await db.execute(stmt)
    reviews = res.scalars().all()
    return [ReviewRead.model_validate(r) for r in reviews]
