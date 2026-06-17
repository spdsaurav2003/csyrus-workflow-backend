import uuid
from typing import Sequence
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from backend.app.models.request import ApprovalRequest
from backend.app.models.action import ReviewAction
from backend.app.schemas.action import ReviewActionCreate

class ReviewerService:
    @staticmethod
    async def get_pending_requests(
        db: AsyncSession, 
        reviewer_id: uuid.UUID
    ) -> Sequence[ApprovalRequest]:
        """
        Retrieves all PENDING requests assigned to a specific reviewer.
        """
        query = (
            select(ApprovalRequest)
            .filter(
                ApprovalRequest.reviewer_id == reviewer_id,
                ApprovalRequest.status == "PENDING"
            )
            .options(selectinload(ApprovalRequest.creator), selectinload(ApprovalRequest.reviewer))
            .order_by(ApprovalRequest.created_at.desc())
        )
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def process_action(
        db: AsyncSession,
        request_id: uuid.UUID,
        action_type: str,  # "APPROVED" or "REJECTED"
        comments: str | None,
        reviewer_id: uuid.UUID
    ) -> ReviewAction:
        """
        Performs the state transition for an approval request and registers the corresponding ReviewAction.
        """
        # Fetch the approval request
        query = (
            select(ApprovalRequest)
            .filter(ApprovalRequest.id == request_id)
            .options(selectinload(ApprovalRequest.creator), selectinload(ApprovalRequest.reviewer))
        )
        result = await db.execute(query)
        request: ApprovalRequest | None = result.scalars().first()
        
        if not request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Approval request not found"
            )
            
        # Verify that this request is assigned to the current reviewer
        if request.reviewer_id != reviewer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to review this request"
            )
            
        # Verify request is in PENDING state
        if request.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"This request has already been processed (Current status: {request.status})"
            )

        # Transition the request status
        request.status = action_type
        
        # Create the review action record
        action_record: ReviewAction = ReviewAction(
            request_id=request_id,
            action=action_type,
            comments=comments,
            reviewed_by=reviewer_id
        )
        db.add(action_record)
        
        await db.commit()
        await db.refresh(action_record)
        
        # Load reviewer relationship for complete response
        action_query = (
            select(ReviewAction)
            .filter(ReviewAction.id == action_record.id)
            .options(selectinload(ReviewAction.reviewer))
        )
        action_res = await db.execute(action_query)
        return action_res.scalars().first()  # type: ignore
