import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String, Text, ForeignKey, Enum as SAEnum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.tenant import Tenant
    from app.db.models.user import User
    from app.db.models.report_section import ReportSection
    from app.db.models.annotation import Annotation
    from app.db.models.pipeline_event import PipelineEvent


class ReportStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    DRAFT = "DRAFT"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


# Valid status transitions
VALID_TRANSITIONS: dict[ReportStatus, set[ReportStatus]] = {
    ReportStatus.PENDING: {ReportStatus.IN_PROGRESS},
    ReportStatus.IN_PROGRESS: {ReportStatus.DRAFT, ReportStatus.PENDING},
    ReportStatus.DRAFT: {ReportStatus.UNDER_REVIEW},
    ReportStatus.UNDER_REVIEW: {ReportStatus.APPROVED, ReportStatus.REJECTED},
    ReportStatus.APPROVED: set(),
    ReportStatus.REJECTED: {ReportStatus.PENDING},
}


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    ticker: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[ReportStatus] = mapped_column(
        SAEnum(ReportStatus, name="reportstatus"),
        default=ReportStatus.PENDING,
        nullable=False,
        index=True,
    )

    # Pipeline tracking
    current_agent: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pipeline_started_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    pipeline_completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Review workflow
    review_requested_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    review_completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )

    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="reports")
    creator: Mapped["User"] = relationship("User", foreign_keys=[created_by], back_populates="created_reports")
    reviewer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by], back_populates="reviewed_reports")
    sections: Mapped[List["ReportSection"]] = relationship(
        "ReportSection", back_populates="report", order_by="ReportSection.order_index"
    )
    annotations: Mapped[List["Annotation"]] = relationship("Annotation", back_populates="report")
    pipeline_events: Mapped[List["PipelineEvent"]] = relationship(
        "PipelineEvent", back_populates="report", order_by="PipelineEvent.occurred_at"
    )
