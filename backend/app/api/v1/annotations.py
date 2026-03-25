import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_user, get_current_tenant, get_report_for_tenant
from app.db.models import User, Tenant, Report, Annotation
from app.schemas.annotation import AnnotationCreate, AnnotationUpdate, AnnotationOut
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/reports", tags=["annotations"])


def _out(a: Annotation) -> AnnotationOut:
    return AnnotationOut(
        id=str(a.id),
        report_id=str(a.report_id),
        section_id=str(a.section_id) if a.section_id else None,
        created_by=str(a.created_by),
        annotation_type=a.annotation_type,
        content=a.content,
        resolved=a.resolved,
        selected_text=a.selected_text,
        char_start=a.char_start,
        char_end=a.char_end,
        created_at=a.created_at.isoformat(),
    )


@router.get("/{report_id}/annotations", response_model=List[AnnotationOut])
async def list_annotations(
    report: Report = Depends(get_report_for_tenant),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Annotation).where(Annotation.report_id == report.id).order_by(Annotation.created_at)
    )
    return [_out(a) for a in result.scalars().all()]


@router.post("/{report_id}/annotations", response_model=AnnotationOut, status_code=201)
async def create_annotation(
    data: AnnotationCreate,
    report: Report = Depends(get_report_for_tenant),
    current_tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ann = Annotation(
        report_id=report.id,
        tenant_id=current_tenant.id,
        created_by=current_user.id,
        section_id=uuid.UUID(data.section_id) if data.section_id else None,
        annotation_type=data.annotation_type,
        content=data.content,
        selected_text=data.selected_text,
        char_start=data.char_start,
        char_end=data.char_end,
    )
    db.add(ann)
    await db.commit()
    await db.refresh(ann)
    return _out(ann)


@router.patch("/{report_id}/annotations/{annotation_id}", response_model=AnnotationOut)
async def update_annotation(
    annotation_id: uuid.UUID,
    data: AnnotationUpdate,
    report: Report = Depends(get_report_for_tenant),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Annotation).where(Annotation.id == annotation_id, Annotation.report_id == report.id)
    )
    ann = result.scalar_one_or_none()
    if not ann:
        raise NotFoundError("Annotation not found")

    if data.content is not None:
        ann.content = data.content
    if data.resolved is not None:
        ann.resolved = data.resolved
        if data.resolved:
            ann.resolved_by = current_user.id
            from datetime import datetime, timezone
            ann.resolved_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(ann)
    return _out(ann)


@router.delete("/{report_id}/annotations/{annotation_id}", status_code=204)
async def delete_annotation(
    annotation_id: uuid.UUID,
    report: Report = Depends(get_report_for_tenant),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Annotation).where(Annotation.id == annotation_id, Annotation.report_id == report.id)
    )
    ann = result.scalar_one_or_none()
    if not ann:
        raise NotFoundError("Annotation not found")
    await db.delete(ann)
    await db.commit()
