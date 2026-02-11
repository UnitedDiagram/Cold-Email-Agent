from datetime import datetime, timedelta, timezone

import httpx
from jose import JWTError, jwt

from app.config import get_settings

# Microsoft's public key endpoint for token validation
MICROSOFT_JWKS_URL = "https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
MICROSOFT_ISSUER = "https://login.microsoftonline.com/{tenant_id}/v2.0"

_jwks_cache: dict[str, object] = {}
_jwks_cache_expiry: datetime | None = None

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.app_secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.app_secret_key, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        raise InvalidTokenError(str(e)) from e


class InvalidTokenError(Exception):
    pass


async def fetch_microsoft_jwks(tenant_id: str) -> dict:
    """Fetch Microsoft's public signing keys for JWT validation."""
    global _jwks_cache, _jwks_cache_expiry
    now = datetime.now(timezone.utc)

    if _jwks_cache_expiry and now < _jwks_cache_expiry and _jwks_cache:
        return _jwks_cache

    url = MICROSOFT_JWKS_URL.format(tenant_id=tenant_id)
    async with httpx.AsyncClient() as client:
        response = await client.get(url, timeout=10.0)
        response.raise_for_status()
        _jwks_cache = response.json()
        _jwks_cache_expiry = now + timedelta(hours=24)
        return _jwks_cache


async def validate_microsoft_token(id_token: str) -> dict:
    """Validate a Microsoft ID token and return the claims."""
    settings = get_settings()

    # Decode header to find the key ID
    unverified_header = jwt.get_unverified_header(id_token)
    kid = unverified_header.get("kid")
    if not kid:
        raise InvalidTokenError("Token header missing 'kid'")

    # Fetch Microsoft's public keys
    jwks = await fetch_microsoft_jwks(settings.azure_tenant_id)

    # Find the matching key
    rsa_key = {}
    for key in jwks.get("keys", []):
        if key["kid"] == kid:
            rsa_key = key
            break

    if not rsa_key:
        raise InvalidTokenError("Unable to find matching signing key")

    try:
        payload = jwt.decode(
            id_token,
            rsa_key,
            algorithms=["RS256"],
            audience=settings.azure_client_id,
            issuer=MICROSOFT_ISSUER.format(tenant_id=settings.azure_tenant_id),
        )
        return payload
    except JWTError as e:
        raise InvalidTokenError(f"Token validation failed: {e}") from e
