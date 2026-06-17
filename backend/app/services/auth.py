import httpx
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from backend.app.core.config import settings
from backend.app.core.security import create_access_token
from backend.app.models.user import User

class AuthService:
    @staticmethod
    def get_google_auth_url() -> str:
        """
        Generates the Google OAuth 2.0 authorization URL.
        """
        base_url: str = "https://accounts.google.com/o/oauth2/v2/auth"
        params: dict[str, str] = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
            "prompt": "select_account"
        }
        query_string: str = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{base_url}?{query_string}"

    @staticmethod
    async def handle_google_callback(db: AsyncSession, code: str) -> str:
        """
        Exchanges the authorization code for a token, retrieves userinfo,
        provisions the user if necessary, and returns a JWT access token.
        """
        token_url: str = "https://oauth2.googleapis.com/token"
        data: dict[str, str] = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response: httpx.Response = await client.post(token_url, data=data)
                response.raise_for_status()
                token_data: dict = response.json()
            except httpx.HTTPStatusError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Google token exchange failed: {e.response.text}"
                )
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Error contacting Google token endpoint: {str(e)}"
                )

            google_access_token: str | None = token_data.get("access_token")
            if not google_access_token:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to retrieve access token from Google."
                )

            userinfo_url: str = "https://www.googleapis.com/oauth2/v3/userinfo"
            headers: dict[str, str] = {"Authorization": f"Bearer {google_access_token}"}
            try:
                userinfo_response: httpx.Response = await client.get(userinfo_url, headers=headers)
                userinfo_response.raise_for_status()
                userinfo: dict = userinfo_response.json()
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Failed to fetch userinfo from Google: {str(e)}"
                )

        google_id: str | None = userinfo.get("sub")
        email: str | None = userinfo.get("email")
        name: str = userinfo.get("name") or userinfo.get("given_name", "Google User")

        if not google_id or not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incomplete user profile received from Google."
            )

        result = await db.execute(
            select(User).filter((User.google_id == google_id) | (User.email == email))
        )
        user: User | None = result.scalars().first()

        if not user:
            # Auto-provision user with default 'Requester' role
            user = User(
                google_id=google_id,
                email=email,
                name=name,
                role="Requester"
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        elif user.google_id != google_id:
            # Link existing email to new google_id
            user.google_id = google_id
            await db.commit()
            await db.refresh(user)

        jwt_token: str = create_access_token(subject=user.id)
        return jwt_token
