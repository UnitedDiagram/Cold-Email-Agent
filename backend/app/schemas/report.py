from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel

from app.db.models.report import ReportStatus
from app.schemas.citation import CitationOut


class ReportCreate(BaseModel):
    ticker: str
    company_name: str


class ReportSectionOut(BaseModel):
    id: str
    section_key: str
    title: str
    content: str
    order_index: int
    agent_source: str
    word_count: int
    citations: List[CitationOut] = []

    model_config = {"from_attributes": True}


class ReportOut(BaseModel):
    id: str
    ticker: str
    company_name: str
    status: ReportStatus
    current_agent: Optional[str]
    pipeline_started_at: Optional[datetime]
    pipeline_completed_at: Optional[datetime]
    error_message: Optional[str]
    review_requested_at: Optional[datetime]
    review_completed_at: Optional[datetime]
    reviewer_notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    sections: List[ReportSectionOut] = []

    model_config = {"from_attributes": True}


class ReportListItem(BaseModel):
    id: str
    ticker: str
    company_name: str
    status: ReportStatus
    current_agent: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReviewSubmit(BaseModel):
    action: str  # "approve" | "reject"
    reviewer_notes: Optional[str] = None


class PipelineEventOut(BaseModel):
    id: str
    agent_name: str
    event_type: str
    message: str
    progress_pct: Optional[int]
    payload: Optional[dict]
    occurred_at: datetime

    model_config = {"from_attributes": True}
