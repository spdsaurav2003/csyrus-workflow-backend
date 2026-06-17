import uuid
from typing import AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from backend.app.core.config import settings
from backend.app.core.security import decode_access_token
from backend.app.database.session import get_db
from backend.app.models.user import User

oauth2_scheme: OAuth2PasswordBearer = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/google/callback"
)

async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    """
    Retrieves the current authenticated user from the database by validating the JWT token.
    """
    credentials_exception: HTTPException = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    
    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise credentials_exception
        
    try:
        user_uuid: uuid.UUID = uuid.UUID(user_id)
    except ValueError:
        raise credentials_exception
        
    result = await db.execute(select(User).filter(User.id == user_uuid))
    user: User | None = result.scalars().first()
    if user is None:
        raise credentials_exception
    return user

async def get_current_requester(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Enforces that the authenticated user must have the Requester role.
    """
    if current_user.role != "Requester":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user does not have enough privileges (Requester role required)",
        )
    return current_user

async def get_current_reviewer(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Enforces that the authenticated user must have the Reviewer role.
    """
    if current_user.role != "Reviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user does not have enough privileges (Reviewer role required)",
        )
    return current_user
