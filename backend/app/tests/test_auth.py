import pytest
from unittest.mock import MagicMock, AsyncMock, patch
import httpx
from sqlalchemy.future import select

from backend.app.models.user import User

pytestmark = pytest.mark.anyio

async def test_google_login_redirect(client: httpx.AsyncClient) -> None:
    """
    Tests that requesting Google login redirects to Google accounts page.
    """
    with patch("backend.app.core.config.settings.GOOGLE_CLIENT_ID", "mock_id"), \
         patch("backend.app.core.config.settings.GOOGLE_CLIENT_SECRET", "mock_secret"):
        response = await client.get("/api/v1/auth/google/login", follow_redirects=False)
        assert response.status_code == 307
        assert "accounts.google.com" in response.headers["location"]

async def test_google_callback_success(client: httpx.AsyncClient, db) -> None:
    """
    Tests that callback endpoint exchanges code, registers new user, and redirects with token.
    """
    mock_token_response = MagicMock()
    mock_token_response.json.return_value = {"access_token": "mock_google_token"}
    mock_token_response.raise_for_status = MagicMock()

    mock_userinfo_response = MagicMock()
    mock_userinfo_response.json.return_value = {
        "sub": "google-oauth-id-123",
        "email": "newoauthuser@example.com",
        "name": "OAuth User"
    }
    mock_userinfo_response.raise_for_status = MagicMock()

    original_get = httpx.AsyncClient.get
    original_post = httpx.AsyncClient.post

    async def mock_get_side_effect(self, url, *args, **kwargs) -> httpx.Response:
        if "googleapis.com" in str(url):
            return mock_userinfo_response
        return await original_get(self, url, *args, **kwargs)

    async def mock_post_side_effect(self, url, *args, **kwargs) -> httpx.Response:
        if "googleapis.com" in str(url):
            return mock_token_response
        return await original_post(self, url, *args, **kwargs)

    with patch("httpx.AsyncClient.get", new=mock_get_side_effect), \
         patch("httpx.AsyncClient.post", new=mock_post_side_effect), \
         patch("backend.app.core.config.settings.GOOGLE_CLIENT_ID", "mock_id"), \
         patch("backend.app.core.config.settings.GOOGLE_CLIENT_SECRET", "mock_secret"):

        response = await client.get("/api/v1/auth/google/callback?code=mock_auth_code", follow_redirects=False)
        assert response.status_code == 307
        redirect_url: str = response.headers["location"]
        assert "http://localhost:5173/auth/callback?token=" in redirect_url
        
        # Verify user registration
        result = await db.execute(select(User).filter(User.email == "newoauthuser@example.com"))
        user: User | None = result.scalars().first()
        assert user is not None
        assert user.role == "Requester"
        assert user.google_id == "google-oauth-id-123"

async def test_auth_me_success(
    client: httpx.AsyncClient, 
    requester_headers: dict[str, str], 
    test_requester: User
) -> None:
    """
    Tests that a request with valid headers returns correct user profile information.
    """
    response = await client.get("/api/v1/auth/me", headers=requester_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_requester.email
    assert data["role"] == "Requester"
    assert data["name"] == test_requester.name

async def test_auth_me_unauthorized(client: httpx.AsyncClient) -> None:
    """
    Tests that a request with invalid token fails with 401.
    """
    response = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalidtoken"})
    assert response.status_code == 401
