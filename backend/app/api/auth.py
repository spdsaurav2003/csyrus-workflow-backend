from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.api.deps import get_db, get_current_user
from backend.app.services.auth import AuthService
from backend.app.schemas.user import UserResponse
from backend.app.models.user import User
from backend.app.core.config import settings

router: APIRouter = APIRouter()

@router.get("/google/login")
def google_login() -> RedirectResponse:
    """
    Redirects the client to Google's OAuth 2.0 Consent Screen.
    """
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google OAuth credentials are not configured on the backend."
        )
    auth_url: str = AuthService.get_google_auth_url()
    return RedirectResponse(url=auth_url)

@router.get("/google/callback")
async def google_callback(code: str, db: AsyncSession = Depends(get_db)) -> RedirectResponse:
    """
    Callback endpoint for Google OAuth. Provisions user and redirects to frontend with JWT.
    """
    try:
        jwt_token: str = await AuthService.handle_google_callback(db, code)
        frontend_url: str = f"http://localhost:5173/auth/callback?token={jwt_token}"
        return RedirectResponse(url=frontend_url)
    except HTTPException as he:
        frontend_error_url: str = f"http://localhost:5173/auth/callback?error={he.detail}"
        return RedirectResponse(url=frontend_error_url)
    except Exception:
        frontend_error_url = "http://localhost:5173/auth/callback?error=Authentication%20failed"
        return RedirectResponse(url=frontend_error_url)

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """
    Returns the currently authenticated user's profile.
    """
    return current_user
