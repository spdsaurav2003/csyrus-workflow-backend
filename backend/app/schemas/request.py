import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from backend.app.schemas.user import UserResponse

class ApprovalRequestBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: str = "MEDIUM"  # "LOW", "MEDIUM", "HIGH"

class ApprovalRequestCreate(ApprovalRequestBase):
    reviewer_id: uuid.UUID

class ApprovalRequestUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    reviewer_id: Optional[uuid.UUID] = None

class ApprovalResponse(ApprovalRequestBase):
    id: uuid.UUID
    status: str  # "PENDING", "APPROVED", "REJECTED"
    created_by: uuid.UUID
    reviewer_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    
    creator: Optional[UserResponse] = None
    reviewer: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
