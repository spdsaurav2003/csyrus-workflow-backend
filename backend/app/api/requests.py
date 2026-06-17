import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_db, get_current_user, get_current_requester
from backend.app.schemas.request import ApprovalRequestCreate, ApprovalRequestUpdate, ApprovalResponse
from backend.app.services.request import RequestService
from backend.app.models.user import User

router: APIRouter = APIRouter()

@router.post("", response_model=ApprovalResponse, status_code=status.HTTP_201_CREATED)
async def create_request(
    request_in: ApprovalRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_requester)
) -> Any:
    """
    Creates a new approval request (Requester role required).
    """
    return await RequestService.create_request(db, request_in, current_user.id)

@router.get("", response_model=list[ApprovalResponse])
async def get_my_requests(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_requester)
) -> Any:
    """
    Retrieves all requests created by the authenticated requester.
    """
    return await RequestService.get_user_requests(db, current_user.id)

@router.get("/{id}", response_model=ApprovalResponse)
async def get_request(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Retrieves a single request by its ID. Enforces that the user must be the creator or the assigned reviewer.
    """
    request = await RequestService.get_request_by_id(db, id)
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found"
        )
    if request.created_by != current_user.id and request.reviewer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this request"
        )
    return request

@router.put("/{id}", response_model=ApprovalResponse)
async def update_request(
    id: uuid.UUID,
    request_in: ApprovalRequestUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_requester)
) -> Any:
    """
    Updates a pending approval request (Creator-only).
    """
    return await RequestService.update_request(db, id, request_in, current_user.id)

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_request(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_requester)
) -> Response:
    """
    Deletes a pending approval request (Creator-only).
    """
    await RequestService.delete_request(db, id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
