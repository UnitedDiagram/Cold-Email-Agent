"""
RegulatoryAgent
Scans multi-year 10-K risk factors and MD&A sections.
LLM (claude-sonnet-4-6) extracts and categorizes material risks.
"""

import structlog

from app.agents.base import AgentBase, AgentContext, CitationDict
from app.config import settings
from app.data_sources.parsers import truncate_for_llm

logger = structlog.get_logger()

_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "material_risks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string"},
                    "risk_title": {"type": "string"},
                    "description": {"type": "string"},
                    "severity": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
                    "citation_key": {"type": "string"},
                },
                "required": ["category", "risk_title", "description", "severity", "citation_key"],
            },
        },
        "mda_key_themes": {
            "type": "array",
            "items": {"type": "string"},
        },
        "regulatory_environment": {"type": "string"},
        "litigation_summary": {"type": "string"},
        "year_over_year_risk_changes": {"type": "string"},
    },
    "required": ["material_risks", "mda_key_themes", "regulatory_environment"],
}


class RegulatoryAgent(AgentBase):
    name = "RegulatoryAgent"

    async def execute(self, context: AgentContext) -> AgentContext:
        md = context.market_data or {}
        filings = md.get("filings", [])
        ticker = context.ticker
        citations: list[dict] = []

        await self._emit("PROGRESS", "Extracting risk factors from 10-K filings", progress_pct=20)

        # Gather risk factor + MDA text from all 10-K filings
        risk_texts = []
        mda_texts = []

        for f in filings:
            if f.get("type") == "10-K":
                sections = f.get("sections", {})
                if sections.get("risk_factors"):
                    risk_texts.append({
                        "date": f["date"],
                        "url": f["url"],
                        "text": truncate_for_llm(sections["risk_factors"], 2500),
                    })
                if sections.get("mda"):
                    mda_texts.append({
                        "date": f["date"],
                        "url": f["url"],
                        "text": truncate_for_llm(sections["mda"], 2500),
                    })

        if not risk_texts:
            await self._emit("PROGRESS", "No 10-K risk factors found — using available data", progress_pct=50)
            risk_texts = [{"date": "unknown", "url": "", "text": "No 10-K risk factor text available."}]

        await self._emit("PROGRESS", "Analyzing risks with Claude", progress_pct=50)

        # Build LLM prompt
        combined_risk = "\n\n---\n\n".join(
            f"[10-K filed {r['date']}]\n{r['text']}" for r in risk_texts[:2]
        )
        combined_mda = "\n\n---\n\n".join(
            f"[MD&A filed {m['date']}]\n{m['text']}" for m in mda_texts[:2]
        )

        prompt = f"""You are a senior equity research analyst specializing in regulatory and risk analysis.

Company: {context.company_name} ({ticker})

RISK FACTORS FROM 10-K FILINGS:
{combined_risk}

MD&A SECTIONS:
{combined_mda}

Analyze the above SEC filings and extract:
1. The most material risks, categorized by type (regulatory, competitive, operational, financial, macro, etc.)
2. Key themes from the MD&A that signal management's priorities and concerns
3. The overall regulatory environment for this company
4. Any litigation or legal proceedings mentioned
5. How risks appear to have changed year-over-year (if multiple years available)

For each risk, assign a citation_key using format: reg_risk_{{category}}_{{n}} (e.g., reg_risk_regulatory_1)
Be precise and analytical. Focus on what is material to the investment thesis."""

        result = await self.llm.structured(
            prompt=prompt,
            output_schema=_OUTPUT_SCHEMA,
            model=settings.CLAUDE_SONNET_MODEL,
            max_tokens=4096,
        )

        await self._emit("PROGRESS", "Building regulatory citations", progress_pct=80)

        # Create citations for each material risk
        for risk in result.get("material_risks", []):
            # Find the filing that sourced this risk
            source_filing = risk_texts[0] if risk_texts else {}
            citations.append(CitationDict(
                source="SEC_EDGAR",
                citation_key=risk.get("citation_key", f"reg_risk_{len(citations)}"),
                excerpt=risk.get("description", "")[:300],
                claim_summary=f"[{risk.get('severity', 'MEDIUM')}] {risk.get('risk_title', '')}",
                url=source_filing.get("url", ""),
                section_ref="10-K Item 1A: Risk Factors",
                filing_type="10-K",
                filing_date=source_filing.get("date"),
            ).__dict__)

        context.regulatory = result
        context.citations.extend(citations)
        logger.info("RegulatoryAgent complete", ticker=ticker, risks=len(result.get("material_risks", [])))
        return context
