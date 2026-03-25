"""
In-process SSE EventBus.

Each report gets an asyncio.Queue. The pipeline publishes events; the
SSE endpoint reads from the queue and streams them to the browser.

For horizontal scaling, replace the dict-of-queues with Redis Streams —
the interface (publish / subscribe / unsubscribe) stays the same.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
import uuid


@dataclass
class PipelineEventMessage:
    report_id: str
    agent_name: str
    event_type: str          # STARTED | PROGRESS | COMPLETED | FAILED | DONE
    message: str
    progress_pct: Optional[int] = None
    payload: Optional[dict] = None
    occurred_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_sse(self) -> str:
        import json
        data = {
            "id": self.id,
            "report_id": self.report_id,
            "agent_name": self.agent_name,
            "event_type": self.event_type,
            "message": self.message,
            "progress_pct": self.progress_pct,
            "payload": self.payload,
            "occurred_at": self.occurred_at,
        }
        return f"data: {json.dumps(data)}\n\n"


class EventBus:
    def __init__(self):
        self._queues: dict[str, list[asyncio.Queue]] = {}

    def subscribe(self, report_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=500)
        self._queues.setdefault(report_id, []).append(q)
        return q

    def unsubscribe(self, report_id: str, queue: asyncio.Queue) -> None:
        listeners = self._queues.get(report_id, [])
        if queue in listeners:
            listeners.remove(queue)
        if not listeners:
            self._queues.pop(report_id, None)

    async def publish(
        self,
        report_id: str,
        agent_name: str,
        event_type: str,
        message: str,
        progress_pct: Optional[int] = None,
        payload: Optional[dict] = None,
    ) -> None:
        event = PipelineEventMessage(
            report_id=report_id,
            agent_name=agent_name,
            event_type=event_type,
            message=message,
            progress_pct=progress_pct,
            payload=payload,
        )
        for q in list(self._queues.get(report_id, [])):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass  # slow consumer — drop oldest or just skip

    async def close(self, report_id: str) -> None:
        """Send a sentinel None to signal pipeline completion."""
        for q in list(self._queues.get(report_id, [])):
            try:
                q.put_nowait(None)
            except asyncio.QueueFull:
                pass


# Global singleton — injected via FastAPI dependency
event_bus = EventBus()
