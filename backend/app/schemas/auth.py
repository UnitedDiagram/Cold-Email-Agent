import uuid

from pydantic import BaseModel, EmailStr, Field


class AuthorizationUrl(BaseModel):
    authorization_url: str


class TokenRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Authorization code from Microsoft OAuth")
    redirect_uri: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserInfo(BaseModel):
    id: uuid.UUID
    microsoft_id: str
    email: str
    display_name: str
    tenant_id: uuid.UUID
    is_active: bool

    model_config = {"from_attributes": True}
