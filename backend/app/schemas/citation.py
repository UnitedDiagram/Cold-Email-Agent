from datetime import date
from typing import Optional
from pydantic import BaseModel


class CitationOut(BaseModel):
    id: str
    source: str
    url: Optional[str]
    section_ref: Optional[str]
    excerpt: str
    citation_key: str
    claim_summary: str
    filing_type: Optional[str]
    filing_date: Optional[date]
    fiscal_year: Optional[int]

    model_config = {"from_attributes": True}
