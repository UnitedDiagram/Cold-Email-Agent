import asyncio
import uuid
from typing import List

from fastapi import APIRouter, Depends, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.dependencies import get_current_user, get_current_tenant, get_report_for_tenant
from app.db.models import User, Tenant, Report
from app.schemas.report import ReportCreate, ReportOut, ReportListItem
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=List[ReportListItem])
async def list_reports(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    reports = await report_service.get_reports(current_tenant.id, db, skip=skip, limit=limit)
    return [ReportListItem.model_validate(r) for r in reports]


@router.post("", response_model=ReportListItem, status_code=201)
async def create_report(
    data: ReportCreate,
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    report = await report_service.create_report(data, current_tenant, current_user, db)
    return ReportListItem.model_validate(report)


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(
    report: Report = Depends(get_report_for_tenant),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    full_report = await report_service.get_report_with_sections(report.id, current_tenant.id, db)
    return ReportOut.model_validate(full_report)


@router.post("/{report_id}/run", status_code=202)
async def run_pipeline(
    background_tasks: BackgroundTasks,
    report: Report = Depends(get_report_for_tenant),
    current_tenant: Tenant = Depends(get_current_tenant),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.pipeline.orchestrator import PipelineOrchestrator
    from app.core.events import event_bus
    from app.rag.retriever import RagRetriever
    from app.llm.client import LLMClient
    from app.config import settings

    orchestrator = PipelineOrchestrator(
        db=db,
        event_bus=event_bus,
        llm_client=LLMClient(api_key=settings.ANTHROPIC_API_KEY),
        rag_retriever=RagRetriever(),
    )

    background_tasks.add_task(
        orchestrator.run,
        report_id=str(report.id),
        tenant_id=str(current_tenant.id),
        ticker=report.ticker,
        company_name=report.company_name,
    )

    return {"status": "pipeline_started", "report_id": str(report.id)}
