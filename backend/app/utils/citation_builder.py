"""
CitationBuilder
Deduplicates citations by (url + excerpt hash) and constructs DB Citation records.
"""

import hashlib
import uuid as uuid_module
from datetime import datetime
from typing import Optional

from app.db.models.citation import Citation


class CitationBuilder:
    def __init__(self):
        self._seen: set[str] = set()
        self._records: list[Citation] = []

    def _dedup_key(self, citation_data: dict) -> str:
        url = citation_data.get("url", "") or ""
        excerpt = citation_data.get("excerpt", "") or ""
        return hashlib.sha256(f"{url}||{excerpt[:200]}".encode()).hexdigest()

    def add(
        self,
        section_id: uuid_module.UUID,
        report_id: uuid_module.UUID,
        tenant_id: uuid_module.UUID,
        citation_data: dict,
    ) -> Optional[Citation]:
        key = self._dedup_key(citation_data)
        if key in self._seen:
            return None
        self._seen.add(key)

        filing_date = None
        raw_date = citation_data.get("filing_date")
        if raw_date and isinstance(raw_date, str):
            try:
                filing_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
            except ValueError:
                pass
        elif hasattr(raw_date, "year"):
            filing_date = raw_date

        record = Citation(
            id=uuid_module.uuid4(),
            section_id=section_id,
            report_id=report_id,
            tenant_id=tenant_id,
            source=citation_data.get("source", "UNKNOWN"),
            url=citation_data.get("url"),
            section_ref=citation_data.get("section_ref"),
            excerpt=citation_data.get("excerpt", "")[:2000],
            citation_key=citation_data.get("citation_key", key[:20]),
            claim_summary=citation_data.get("claim_summary", "")[:500],
            filing_type=citation_data.get("filing_type"),
            filing_date=filing_date,
            fiscal_year=citation_data.get("fiscal_year"),
        )
        self._records.append(record)
        return record

    def build(self) -> list[Citation]:
        return self._records
