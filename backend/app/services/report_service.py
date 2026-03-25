import uuid
from datetime import datetime, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, InvalidStatusTransitionError
from app.db.models import Report, ReportStatus, VALID_TRANSITIONS, Tenant, User
from app.schemas.report import ReportCreate


async def create_report(data: ReportCreate, tenant: Tenant, user: User, db: AsyncSession) -> Report:
    report = Report(
        tenant_id=tenant.id,
        created_by=user.id,
        ticker=data.ticker.upper().strip(),
        company_name=data.company_name.strip(),
        status=ReportStatus.PENDING,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return report


async def get_reports(tenant_id: uuid.UUID, db: AsyncSession, skip: int = 0, limit: int = 50) -> List[Report]:
    result = await db.execute(
        select(Report)
        .where(Report.tenant_id == tenant_id)
        .order_by(Report.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_report_with_sections(report_id: uuid.UUID, tenant_id: uuid.UUID, db: AsyncSession) -> Report:
    result = await db.execute(
        select(Report)
        .where(Report.id == report_id, Report.tenant_id == tenant_id)
        .options(
            selectinload(Report.sections).selectinload("citations"),
            selectinload(Report.pipeline_events),
        )
    )
    report = result.scalar_one_or_none()
    if not report:
        raise NotFoundError("Report not found")
    return report


async def transition_status(
    report: Report,
    new_status: ReportStatus,
    db: AsyncSession,
    **extra_fields,
) -> Report:
    allowed = VALID_TRANSITIONS.get(report.status, set())
    if new_status not in allowed:
        raise InvalidStatusTransitionError(report.status.value, new_status.value)

    report.status = new_status
    for k, v in extra_fields.items():
        setattr(report, k, v)
    report.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(report)
    return report


async def approve_report(report: Report, reviewer: User, notes: str | None, db: AsyncSession) -> Report:
    return await transition_status(
        report,
        ReportStatus.APPROVED,
        db,
        reviewed_by=reviewer.id,
        reviewer_notes=notes,
        review_completed_at=datetime.now(timezone.utc),
    )


async def reject_report(report: Report, reviewer: User, notes: str | None, db: AsyncSession) -> Report:
    return await transition_status(
        report,
        ReportStatus.REJECTED,
        db,
        reviewed_by=reviewer.id,
        reviewer_notes=notes,
        review_completed_at=datetime.now(timezone.utc),
    )
