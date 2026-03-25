import asyncio
import uuid
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.core.events import event_bus
from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.db.models import Report, User, Tenant

router = APIRouter(prefix="/reports", tags=["pipeline"])


async def _get_report_for_stream(report_id: uuid.UUID, token: str) -> Optional[Report]:
    """
    Auth for SSE — EventSource cannot send headers, so we accept token as query param.
    Validates the JWT and checks report belongs to the user's tenant.
    """
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        return None

    tenant_id = payload.get("tenant_id")
    if not tenant_id:
        return None

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Report).where(
                Report.id == report_id,
                Report.tenant_id == uuid.UUID(tenant_id),
            )
        )
        return result.scalar_one_or_none()


@router.get("/{report_id}/stream")
async def stream_pipeline(
    report_id: uuid.UUID,
    token: str = Query(..., description="JWT access token"),
):
    """Server-Sent Events endpoint for real-time pipeline progress."""
    report = await _get_report_for_stream(report_id, token)
    if not report:
        from fastapi.responses import Response
        return Response(status_code=401)

    rid = str(report.id)

    async def event_generator():
        queue = event_bus.subscribe(rid)
        try:
            yield "data: {\"type\": \"connected\"}\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30)
                    if event is None:  # sentinel — pipeline done
                        yield "data: {\"type\": \"done\"}\n\n"
                        break
                    yield event.to_sse()
                except asyncio.TimeoutError:
                    yield "data: {\"type\": \"keepalive\"}\n\n"
        finally:
            event_bus.unsubscribe(rid, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
