from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AuthorizationUrl, TokenRequest, TokenResponse, UserInfo
from app.services.auth_service import authenticate_user, get_authorization_url

router = APIRouter()


@router.get("/login", response_model=AuthorizationUrl)
async def login(state: str | None = None) -> AuthorizationUrl:
    """Get the Microsoft OAuth2 authorization URL."""
    url = get_authorization_url(state=state)
    return AuthorizationUrl(authorization_url=url)


@router.post("/callback", response_model=TokenResponse)
async def callback(
    request: TokenRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Exchange authorization code for access token."""
    try:
        _user, access_token = await authenticate_user(
            code=request.code,
            db=db,
            redirect_uri=request.redirect_uri,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Authentication failed: {e}",
        ) from e

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=3600,
    )


@router.get("/me", response_model=UserInfo)
async def get_me(user: User = Depends(get_current_user)) -> UserInfo:
    """Get current authenticated user info."""
    return UserInfo.model_validate(user)
