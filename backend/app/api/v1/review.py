from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_user, get_current_tenant, get_report_for_tenant
from app.db.models import User, Tenant, Report, ReportStatus
from app.schemas.report import ReportListItem
from app.services import report_service
from app.core.exceptions import BadRequestError

router = APIRouter(prefix="/reports", tags=["review"])


@router.post("/{report_id}/approve", response_model=ReportListItem)
async def approve_report(
    notes: str | None = None,
    report: Report = Depends(get_report_for_tenant),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if report.status != ReportStatus.UNDER_REVIEW:
        raise BadRequestError(f"Report must be UNDER_REVIEW to approve (current: {report.status.value})")
    updated = await report_service.approve_report(report, current_user, notes, db)

    # Ingest approved report into RAG in background
    _ingest_to_rag_background(str(updated.id), str(updated.tenant_id))

    return ReportListItem.model_validate(updated)


@router.post("/{report_id}/reject", response_model=ReportListItem)
async def reject_report(
    notes: str | None = None,
    report: Report = Depends(get_report_for_tenant),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if report.status != ReportStatus.UNDER_REVIEW:
        raise BadRequestError(f"Report must be UNDER_REVIEW to reject (current: {report.status.value})")
    updated = await report_service.reject_report(report, current_user, notes, db)
    return ReportListItem.model_validate(updated)


def _ingest_to_rag_background(report_id: str, tenant_id: str) -> None:
    """Fire-and-forget RAG ingestion. Runs in a thread pool to avoid blocking."""
    import asyncio
    import threading

    def _run():
        loop = asyncio.new_event_loop()
        try:
            from app.rag.embedder import ingest_report
            loop.run_until_complete(ingest_report(report_id, tenant_id))
        except Exception:
            pass  # Non-critical — RAG ingestion failure should not break the review flow
        finally:
            loop.close()

    t = threading.Thread(target=_run, daemon=True)
    t.start()
