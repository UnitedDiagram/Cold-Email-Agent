import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.security import InvalidTokenError, decode_access_token

# Context variable for current tenant — accessible from anywhere in the request lifecycle
current_tenant_id: ContextVar[uuid.UUID | None] = ContextVar("current_tenant_id", default=None)


class TenantIsolationMiddleware(BaseHTTPMiddleware):
    """Extract tenant_id from JWT and set it in context for the request lifecycle.

    This ensures all database queries can be scoped to the current tenant.
    """

    EXCLUDED_PATHS = {"/health", "/docs", "/redoc", "/openapi.json", "/api/v1/auth/login"}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in self.EXCLUDED_PATHS:
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]
            try:
                payload = decode_access_token(token)
                tenant_id_str = payload.get("tenant_id")
                if tenant_id_str:
                    current_tenant_id.set(uuid.UUID(tenant_id_str))
            except (InvalidTokenError, ValueError):
                pass

        response = await call_next(request)
        current_tenant_id.set(None)
        return response
