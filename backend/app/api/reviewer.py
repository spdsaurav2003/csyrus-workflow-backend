import uuid
from typing import Any
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from backend.app.api.deps import get_db, get_current_reviewer
from backend.app.schemas.request import ApprovalResponse
from backend.app.schemas.action import ReviewActionResponse
from backend.app.services.reviewer import ReviewerService
from backend.app.models.user import User

router: APIRouter = APIRouter()

class ReviewComment(BaseModel):
    comments: str | None = Field(default=None, description="Optional reviewer comments")

@router.get("/requests", response_model=list[ApprovalResponse])
async def get_reviewer_requests(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_reviewer)
) -> Any:
    """
    Retrieves all pending approval requests assigned to the currently authenticated reviewer.
    """
    return await ReviewerService.get_pending_requests(db, current_user.id)

@router.post("/requests/{id}/approve", response_model=ReviewActionResponse)
async def approve_request(
    id: uuid.UUID,
    payload: ReviewComment,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_reviewer)
) -> Any:
    """
    Approves a pending request (Reviewer-only).
    """
    return await ReviewerService.process_action(
        db=db,
        request_id=id,
        action_type="APPROVED",
        comments=payload.comments,
        reviewer_id=current_user.id
    )

@router.post("/requests/{id}/reject", response_model=ReviewActionResponse)
async def reject_request(
    id: uuid.UUID,
    payload: ReviewComment,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_reviewer)
) -> Any:
    """
    Rejects a pending request (Reviewer-only).
    """
    return await ReviewerService.process_action(
        db=db,
        request_id=id,
        action_type="REJECTED",
        comments=payload.comments,
        reviewer_id=current_user.id
    )
