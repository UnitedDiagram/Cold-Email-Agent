from httpx import AsyncClient

from app.core.security import create_access_token, decode_access_token, InvalidTokenError
import pytest


class TestAccessToken:
    def test_create_and_decode(self, test_settings):
        token = create_access_token(data={"sub": "user-123", "tenant_id": "tenant-456"})
        payload = decode_access_token(token)

        assert payload["sub"] == "user-123"
        assert payload["tenant_id"] == "tenant-456"
        assert "exp" in payload

    def test_invalid_token(self):
        with pytest.raises(InvalidTokenError):
            decode_access_token("invalid.token.here")

    def test_empty_token(self):
        with pytest.raises(InvalidTokenError):
            decode_access_token("")


class TestAuthEndpoints:
    async def test_get_login_url(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/login")
        assert response.status_code == 200
        data = response.json()
        assert "authorization_url" in data
        assert "login.microsoftonline.com" in data["authorization_url"]
        assert "client_id=" in data["authorization_url"]

    async def test_get_me(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "testuser@example.com"
        assert data["display_name"] == "Test User"
        assert "id" in data
        assert "tenant_id" in data
