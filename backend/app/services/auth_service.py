import uuid
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.security import create_access_token, validate_microsoft_token
from app.models.tenant import Tenant
from app.models.user import User

MICROSOFT_AUTH_URL = "https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/authorize"
MICROSOFT_TOKEN_URL = "https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"

# Scopes: openid + profile + email for identity, Mail.ReadWrite for Outlook drafts
SCOPES = [
    "openid",
    "profile",
    "email",
    "offline_access",
    "Mail.ReadWrite",
]


def get_authorization_url(state: str | None = None) -> str:
    """Build the Microsoft OAuth2 authorization URL."""
    settings = get_settings()
    params = {
        "client_id": settings.azure_client_id,
        "response_type": "code",
        "redirect_uri": settings.azure_redirect_uri,
        "scope": " ".join(SCOPES),
        "response_mode": "query",
    }
    if state:
        params["state"] = state

    base_url = MICROSOFT_AUTH_URL.format(tenant_id=settings.azure_tenant_id)
    return f"{base_url}?{urlencode(params)}"


async def exchange_code_for_tokens(code: str, redirect_uri: str | None = None) -> dict:
    """Exchange an authorization code for tokens."""
    settings = get_settings()
    data = {
        "client_id": settings.azure_client_id,
        "client_secret": settings.azure_client_secret,
        "code": code,
        "redirect_uri": redirect_uri or settings.azure_redirect_uri,
        "grant_type": "authorization_code",
        "scope": " ".join(SCOPES),
    }

    token_url = MICROSOFT_TOKEN_URL.format(tenant_id=settings.azure_tenant_id)
    async with httpx.AsyncClient() as client:
        response = await client.post(token_url, data=data, timeout=15.0)
        response.raise_for_status()
        return response.json()


async def authenticate_user(code: str, db: AsyncSession, redirect_uri: str | None = None) -> tuple[User, str]:
    """Full authentication flow: exchange code → validate token → upsert user → return JWT.

    Returns:
        Tuple of (User, access_token)
    """
    # Step 1: Exchange code for Microsoft tokens
    token_data = await exchange_code_for_tokens(code, redirect_uri)
    id_token = token_data.get("id_token")
    if not id_token:
        raise ValueError("No id_token in response")

    # Step 2: Validate the Microsoft ID token
    claims = await validate_microsoft_token(id_token)

    microsoft_id = claims.get("oid") or claims.get("sub")
    email = claims.get("preferred_username") or claims.get("email", "")
    display_name = claims.get("name", email)
    ms_tenant_id = claims.get("tid", "")

    if not microsoft_id:
        raise ValueError("Token missing user identifier")

    # Step 3: Find or create tenant
    tenant = await _get_or_create_tenant(db, ms_tenant_id)

    # Step 4: Find or create user
    user = await _get_or_create_user(
        db,
        microsoft_id=microsoft_id,
        email=email,
        display_name=display_name,
        tenant_id=tenant.id,
    )

    # Step 5: Store refresh token (encrypted in production)
    refresh_token = token_data.get("refresh_token")
    if refresh_token:
        user.encrypted_refresh_token = refresh_token
        await db.flush()

    # Step 6: Issue our own JWT
    access_token = create_access_token(
        data={"sub": str(user.id), "tenant_id": str(user.tenant_id)}
    )

    return user, access_token


async def _get_or_create_tenant(db: AsyncSession, azure_tenant_id: str) -> Tenant:
    result = await db.execute(
        select(Tenant).where(Tenant.azure_tenant_id == azure_tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        tenant = Tenant(
            id=uuid.uuid4(),
            name=f"Tenant-{azure_tenant_id[:8]}",
            azure_tenant_id=azure_tenant_id,
        )
        db.add(tenant)
        await db.flush()

    return tenant


async def _get_or_create_user(
    db: AsyncSession,
    microsoft_id: str,
    email: str,
    display_name: str,
    tenant_id: uuid.UUID,
) -> User:
    result = await db.execute(
        select(User).where(User.microsoft_id == microsoft_id)
    )
    user = result.scalar_one_or_none()

    if user:
        user.email = email
        user.display_name = display_name
        await db.flush()
    else:
        user = User(
            id=uuid.uuid4(),
            microsoft_id=microsoft_id,
            email=email,
            display_name=display_name,
            tenant_id=tenant_id,
        )
        db.add(user)
        await db.flush()

    return user
