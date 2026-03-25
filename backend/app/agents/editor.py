"""
EditorAgent
Refines the Writer's draft into high-signal insights.
Focus: thesis drift, mispriced assumptions, actionable edge.
Uses claude-opus-4-6.
"""

import structlog

from app.agents.base import AgentBase, AgentContext
from app.config import settings

logger = structlog.get_logger()

_EDITOR_SCHEMA = {
    "type": "object",
    "properties": {
        "edited_sections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "section_key": {"type": "string"},
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                    "word_count": {"type": "integer"},
                    "changes_made": {"type": "string"},
                },
                "required": ["section_key", "title", "content", "word_count"],
            },
        },
        "editorial_notes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "section": {"type": "string"},
                    "issue": {"type": "string"},
                    "recommendation": {"type": "string"},
                },
            },
        },
        "thesis_drift_signals": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Specific signals that could indicate the investment thesis is changing",
        },
        "mispriced_assumptions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "assumption": {"type": "string"},
                    "current_market_view": {"type": "string"},
                    "our_view": {"type": "string"},
                    "potential_impact": {"type": "string"},
                },
            },
        },
        "actionable_edge": {
            "type": "string",
            "description": "The single most important insight that gives our research an edge over consensus",
        },
        "final_recommendation": {"type": "string", "enum": ["BUY", "HOLD", "SELL", "STRONG_BUY", "STRONG_SELL"]},
        "final_price_target": {"type": "number"},
        "conviction_level": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
        "key_catalysts": {
            "type": "array",
            "items": {"type": "string"},
        },
        "key_risks_to_thesis": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "edited_sections",
        "thesis_drift_signals",
        "mispriced_assumptions",
        "actionable_edge",
        "final_recommendation",
        "final_price_target",
        "conviction_level",
    ],
}


class EditorAgent(AgentBase):
    name = "EditorAgent"

    async def execute(self, context: AgentContext) -> AgentContext:
        ticker = context.ticker
        draft = context.writer_draft or {}
        val = context.valuation or {}
        reg = context.regulatory or {}
        sent = context.sentiment or {}

        await self._emit("PROGRESS", "Reviewing draft for signal quality", progress_pct=20)

        sections_text = "\n\n".join(
            f"## {s.get('title', '')}\n{s.get('content', '')}"
            for s in draft.get("sections", [])
        )

        prompt = f"""You are the Editorial Director of an elite institutional equity research firm. You are reviewing and editing a draft research report before it goes to the Senior Analyst for final sign-off.

COMPANY: {context.company_name} ({ticker})
DRAFT RECOMMENDATION: {draft.get('recommendation', 'HOLD')} @ ${draft.get('price_target', 'N/A')}

DRAFT REPORT:
{sections_text[:12000]}

VALUATION CONTEXT:
DCF implied price: ${val.get('dcf', {}).get('implied_price_per_share', 'N/A')}
Upside/downside: {val.get('upside_downside_pct', 'N/A')}%
Comps premium/discount: {val.get('comps', {}).get('premium_discount_to_peers_pct', 'N/A')}%

RISK CONTEXT:
Top risk severity: {', '.join(r.get('risk_title', '') for r in reg.get('material_risks', [])[:3])}

SENTIMENT CONTEXT:
Overall: {sent.get('overall_sentiment_score', 'N/A')}
Edge identified: {sent.get('edge', 'N/A')}

Your editorial tasks:
1. **Edit each section** — sharpen prose, eliminate hedging language, ensure every claim is supported by a citation [^key], improve signal-to-noise ratio
2. **Identify thesis drift signals** — specific, measurable events/metrics that would indicate the thesis is changing
3. **Surface mispriced assumptions** — where does consensus view differ from our analysis? What is the market getting wrong?
4. **Distill the actionable edge** — the single most important insight that differentiates this report from consensus research
5. **Set final recommendation + conviction** — based on the full analysis

EDITORIAL STANDARDS:
- Cut anything that doesn't add analytical value
- Every section must be tighter than the draft
- Citations [^key] must be preserved or added where missing
- The executive summary must lead with the recommendation and 3 key reasons
- Thesis drift signals must be specific and measurable, not vague
- The actionable edge must be concrete — what specific thing can a PM act on?"""

        result = await self.llm.structured(
            prompt=prompt,
            output_schema=_EDITOR_SCHEMA,
            model=settings.CLAUDE_OPUS_MODEL,
            max_tokens=16000,
            system="You are the most demanding editorial director in institutional equity research. You reject vague analysis. You require every claim to be cited, every recommendation to be actionable, and every insight to be original.",
        )

        await self._emit("PROGRESS", "Editorial refinement complete", progress_pct=90)

        context.editor_output = {
            "sections": result.get("edited_sections", []),
            "editorial_notes": result.get("editorial_notes", []),
            "thesis_drift_signals": result.get("thesis_drift_signals", []),
            "mispriced_assumptions": result.get("mispriced_assumptions", []),
            "actionable_edge": result.get("actionable_edge", ""),
            "final_recommendation": result.get("final_recommendation", "HOLD"),
            "final_price_target": result.get("final_price_target"),
            "conviction_level": result.get("conviction_level", "MEDIUM"),
            "key_catalysts": result.get("key_catalysts", []),
            "key_risks_to_thesis": result.get("key_risks_to_thesis", []),
        }

        logger.info(
            "EditorAgent complete",
            ticker=ticker,
            recommendation=result.get("final_recommendation"),
            conviction=result.get("conviction_level"),
            edge=result.get("actionable_edge", "")[:80],
        )
        return context
