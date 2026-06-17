import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict

class UserBase(BaseModel):
    name: str
    email: EmailStr
    role: str = "Requester"  # "Requester" or "Reviewer"

class UserCreate(UserBase):
    google_id: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None

class UserResponse(UserBase):
    id: uuid.UUID
    google_id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
