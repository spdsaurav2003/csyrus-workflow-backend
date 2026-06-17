import uuid
from typing import Sequence
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from backend.app.models.request import ApprovalRequest
from backend.app.models.user import User
from backend.app.schemas.request import ApprovalRequestCreate, ApprovalRequestUpdate

class RequestService:
    @staticmethod
    async def create_request(
        db: AsyncSession, 
        obj_in: ApprovalRequestCreate, 
        creator_id: uuid.UUID
    ) -> ApprovalRequest:
        """
        Creates a new approval request and validates reviewer constraints.
        """
        # Validate reviewer exists and is indeed a Reviewer
        result = await db.execute(select(User).filter(User.id == obj_in.reviewer_id))
        reviewer: User | None = result.scalars().first()
        if not reviewer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assigned reviewer not found"
            )
        if reviewer.role != "Reviewer":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assigned user is not a Reviewer"
            )
            
        db_obj: ApprovalRequest = ApprovalRequest(
            title=obj_in.title,
            description=obj_in.description,
            priority=obj_in.priority,
            status="PENDING",
            created_by=creator_id,
            reviewer_id=obj_in.reviewer_id
        )
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        
        # Load relationships to construct a complete response schema
        query = (
            select(ApprovalRequest)
            .filter(ApprovalRequest.id == db_obj.id)
            .options(selectinload(ApprovalRequest.creator), selectinload(ApprovalRequest.reviewer))
        )
        res = await db.execute(query)
        return res.scalars().first()  # type: ignore

    @staticmethod
    async def get_user_requests(
        db: AsyncSession, 
        user_id: uuid.UUID
    ) -> Sequence[ApprovalRequest]:
        """
        Retrieves all requests created by a specific user.
        """
        query = (
            select(ApprovalRequest)
            .filter(ApprovalRequest.created_by == user_id)
            .options(selectinload(ApprovalRequest.creator), selectinload(ApprovalRequest.reviewer))
            .order_by(ApprovalRequest.created_at.desc())
        )
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_request_by_id(
        db: AsyncSession, 
        request_id: uuid.UUID
    ) -> ApprovalRequest | None:
        """
        Retrieves a single request by its ID.
        """
        query = (
            select(ApprovalRequest)
            .filter(ApprovalRequest.id == request_id)
            .options(
                selectinload(ApprovalRequest.creator), 
                selectinload(ApprovalRequest.reviewer),
                selectinload(ApprovalRequest.actions)
            )
        )
        result = await db.execute(query)
        return result.scalars().first()

    @staticmethod
    async def update_request(
        db: AsyncSession, 
        request_id: uuid.UUID, 
        obj_in: ApprovalRequestUpdate, 
        current_user_id: uuid.UUID
    ) -> ApprovalRequest:
        """
        Updates an existing request. Restricts modification to owner and PENDING status.
        """
        request = await RequestService.get_request_by_id(db, request_id)
        if not request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Approval request not found"
            )
        
        if request.created_by != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to edit this request"
            )
            
        if request.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending requests can be modified"
            )
            
        update_data = obj_in.model_dump(exclude_unset=True)
        
        if "reviewer_id" in update_data and update_data["reviewer_id"] is not None:
            # Validate new reviewer
            result = await db.execute(select(User).filter(User.id == update_data["reviewer_id"]))
            reviewer: User | None = result.scalars().first()
            if not reviewer:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Assigned reviewer not found"
                )
            if reviewer.role != "Reviewer":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assigned user is not a Reviewer"
                )
        
        for field, value in update_data.items():
            setattr(request, field, value)
            
        await db.commit()
        await db.refresh(request)
        return request

    @staticmethod
    async def delete_request(
        db: AsyncSession, 
        request_id: uuid.UUID, 
        current_user_id: uuid.UUID
    ) -> None:
        """
        Deletes a request. Restricts delete operation to owner and PENDING status.
        """
        request = await RequestService.get_request_by_id(db, request_id)
        if not request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Approval request not found"
            )
        
        if request.created_by != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to delete this request"
            )
            
        if request.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending requests can be deleted"
            )
            
        await db.delete(request)
        await db.commit()
