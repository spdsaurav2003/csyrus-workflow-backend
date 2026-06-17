import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from backend.app.schemas.user import UserResponse

class ReviewActionBase(BaseModel):
    action: str  # "APPROVED", "REJECTED"
    comments: Optional[str] = None

class ReviewActionCreate(ReviewActionBase):
    pass

class ReviewActionResponse(ReviewActionBase):
    id: uuid.UUID
    request_id: uuid.UUID
    reviewed_by: uuid.UUID
    reviewed_at: datetime
    
    reviewer: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)
