import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import String, Text, Integer, ForeignKey, Date, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Citation(Base):
    __tablename__ = "citations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    section_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("report_sections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    report_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Core provenance — every claim has these fields
    source: Mapped[str] = mapped_column(String(100), nullable=False)       # "SEC_EDGAR" | "YFINANCE" | "RAG_MEMORY"
    url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)         # direct link to filing
    section_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # "10-K Item 1A"
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)              # verbatim cited text
    citation_key: Mapped[str] = mapped_column(String(100), nullable=False)  # matches [^key] in markdown
    claim_summary: Mapped[str] = mapped_column(Text, nullable=False)        # one-sentence description

    # Filing metadata
    filing_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)   # "10-K", "10-Q", "8-K"
    filing_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fiscal_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)

    section: Mapped["ReportSection"] = relationship("ReportSection", back_populates="citations")  # type: ignore[name-defined]
