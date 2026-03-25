"""
WriterAgent
Synthesizes all prior agent outputs into a structured 30-50 page research report draft.
Uses claude-opus-4-6 for quality. Every claim includes an inline [^citation_key] reference.
"""

import structlog

from app.agents.base import AgentBase, AgentContext
from app.config import settings

logger = structlog.get_logger()

# Sections to generate in order
REPORT_SECTIONS = [
    {
        "key": "executive_summary",
        "title": "Executive Summary",
        "instructions": "2-3 page overview: investment thesis, key findings, recommendation, price target range. Be direct — lead with the thesis.",
    },
    {
        "key": "company_overview",
        "title": "Company Overview",
        "instructions": "Business model, revenue streams, competitive positioning, market opportunity. Include sector and industry context.",
    },
    {
        "key": "financial_performance",
        "title": "Financial Performance Analysis",
        "instructions": "Revenue, EBITDA, net income, cash flow trends. Reference specific financial data points. Include margin analysis.",
    },
    {
        "key": "valuation_analysis",
        "title": "Valuation Analysis",
        "instructions": "DCF model, comparable company analysis, bull/bear/base case prices. Explain all key assumptions.",
    },
    {
        "key": "risk_assessment",
        "title": "Risk Assessment",
        "instructions": "Material risks from 10-K filings, ranked by severity. For each risk: description, potential impact, mitigation factors.",
    },
    {
        "key": "sentiment_positioning",
        "title": "Market Sentiment & Positioning",
        "instructions": "Insider activity, institutional ownership changes, short interest signals. What are smart money signals telling us?",
    },
    {
        "key": "investment_thesis",
        "title": "Investment Thesis",
        "instructions": "Bull case, bear case, base case. Thesis drift signals to watch. Key catalysts and timeline.",
    },
    {
        "key": "appendix_data",
        "title": "Appendix: Data Tables",
        "instructions": "Key financial metrics table, valuation summary table, peer comparison table.",
    },
]

_SECTION_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "content": {"type": "string"},
        "word_count": {"type": "integer"},
    },
    "required": ["title", "content", "word_count"],
}

_FULL_REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "sections": {
            "type": "array",
            "items": _SECTION_SCHEMA,
        },
        "total_pages_estimate": {"type": "integer"},
        "recommendation": {"type": "string", "enum": ["BUY", "HOLD", "SELL", "STRONG_BUY", "STRONG_SELL"]},
        "price_target": {"type": "number"},
        "price_target_basis": {"type": "string"},
    },
    "required": ["sections", "recommendation", "price_target"],
}


def _build_context_summary(context: AgentContext) -> str:
    """Summarize all agent outputs into a compact LLM-readable context."""
    md = context.market_data or {}
    val = context.valuation or {}
    reg = context.regulatory or {}
    sent = context.sentiment or {}

    fund = md.get("fundamentals", {})
    dcf = val.get("dcf", {})
    comps = val.get("comps", {})

    # Build citation index string
    cite_index = "\n".join(
        f"[^{c['citation_key']}]: {c['claim_summary']} (Source: {c['source']})"
        for c in context.citations[:40]  # include first 40 citations in index
    )

    risks = reg.get("material_risks", [])
    top_risks = "\n".join(
        f"  [{r.get('severity')}] {r.get('risk_title')}: {r.get('description', '')[:150]}"
        for r in risks[:5]
    )

    return f"""COMPANY: {context.company_name} ({context.ticker})

=== FINANCIAL DATA ===
Market Cap: ${fund.get('market_cap', 'N/A'):,}
Revenue TTM: ${fund.get('revenue_ttm', 'N/A'):,}
EBITDA: ${fund.get('ebitda', 'N/A'):,}
Current Price: ${fund.get('current_price', 'N/A')}
Sector: {fund.get('sector', 'N/A')} | Industry: {fund.get('industry', 'N/A')}
Beta: {fund.get('beta', 'N/A')}
52-week: ${fund.get('fifty_two_week_low', 'N/A')} – ${fund.get('fifty_two_week_high', 'N/A')}

=== DCF VALUATION ===
WACC: {dcf.get('wacc', 'N/A'):.1%} | Growth: {dcf.get('revenue_growth_rate', 'N/A'):.1%}
Implied price: ${dcf.get('implied_price_per_share', 'N/A'):.2f}
Bear case: ${dcf.get('bear_case_price', 'N/A'):.2f} | Bull case: ${dcf.get('bull_case_price', 'N/A'):.2f}
Upside/downside: {val.get('upside_downside_pct', 'N/A')}%
{val.get('narration', '')}

=== COMPARABLE COMPANIES ===
EV/EBITDA: {comps.get('subject_ev_ebitda', 'N/A')}x vs sector median {comps.get('sector_median_ev_ebitda', 'N/A')}x
P/E: {comps.get('subject_pe', 'N/A')}x vs sector median {comps.get('sector_median_pe', 'N/A')}x
Premium/discount to peers: {comps.get('premium_discount_to_peers_pct', 'N/A')}%

=== TOP RISKS ===
{top_risks}

Regulatory environment: {reg.get('regulatory_environment', 'N/A')}
MD&A themes: {', '.join(reg.get('mda_key_themes', [])[:5])}

=== SENTIMENT ===
Overall: {sent.get('overall_sentiment_score', 'N/A')}
Insider signal: {sent.get('insider_signal', {}).get('overall_sentiment', 'N/A')}
Key themes: {', '.join(sent.get('key_sentiment_themes', [])[:4])}
Edge: {sent.get('edge', 'N/A')}

=== CITATION INDEX ===
{cite_index}

=== RAG CONTEXT (prior research on this company/sector) ===
{chr(10).join(c.get('content', '') for c in context.rag_context[:3])}
"""


class WriterAgent(AgentBase):
    name = "WriterAgent"

    async def execute(self, context: AgentContext) -> AgentContext:
        ticker = context.ticker
        await self._emit("PROGRESS", "Building report context", progress_pct=10)

        context_summary = _build_context_summary(context)

        # Inject RAG context if available
        if context.rag_context:
            await self._emit("PROGRESS", f"Incorporating {len(context.rag_context)} prior research documents", progress_pct=15)

        await self._emit("PROGRESS", "Generating full research report with Claude Opus", progress_pct=20)

        section_descriptions = "\n".join(
            f"{i+1}. **{s['title']}**: {s['instructions']}"
            for i, s in enumerate(REPORT_SECTIONS)
        )

        prompt = f"""You are the Lead Equity Research Analyst at an institutional research firm writing a comprehensive research report.

{context_summary}

Generate a complete, institutional-quality equity research report for {context.company_name} ({ticker}).

SECTIONS TO WRITE:
{section_descriptions}

CITATION REQUIREMENTS (CRITICAL):
- Every factual claim, data point, or figure MUST be followed by [^citation_key] referencing the citation index above
- If you state a financial metric, cite it with the appropriate yfinance or EDGAR citation key
- If you reference a risk factor, use the reg_risk_* citation keys
- Create the section content in markdown format with proper headers, tables, and bullet points
- Each section should be 300-600 words (Executive Summary: 500-800 words)

QUALITY STANDARDS:
- Write at the level of a bulge-bracket sell-side research report
- Be specific and analytical — avoid vague platitudes
- Include actual numbers, percentages, and comparisons
- Flag key uncertainties and where your analysis has limitations
- Use markdown tables for financial data comparisons"""

        result = await self.llm.structured(
            prompt=prompt,
            output_schema=_FULL_REPORT_SCHEMA,
            model=settings.CLAUDE_OPUS_MODEL,
            max_tokens=16000,
            system="You are an expert institutional equity research analyst. Your reports are read by portfolio managers at top hedge funds and asset managers. Be precise, data-driven, and analytically rigorous.",
        )

        await self._emit("PROGRESS", "Report draft generated", progress_pct=95)

        context.writer_draft = {
            "sections": result.get("sections", []),
            "recommendation": result.get("recommendation", "HOLD"),
            "price_target": result.get("price_target"),
            "price_target_basis": result.get("price_target_basis", ""),
            "total_pages_estimate": result.get("total_pages_estimate", 30),
        }

        total_words = sum(s.get("word_count", 0) for s in result.get("sections", []))
        logger.info("WriterAgent complete", ticker=ticker, sections=len(result.get("sections", [])), words=total_words)
        return context
