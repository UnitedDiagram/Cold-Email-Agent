"""
SentimentAgent
Analyzes insider trading activity, short interest, and institutional ownership changes.
Data from yfinance; LLM (claude-sonnet-4-6) interprets the signals.
"""

import structlog

from app.agents.base import AgentBase, AgentContext, CitationDict
from app.config import settings

logger = structlog.get_logger()

_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "insider_signal": {
            "type": "object",
            "properties": {
                "overall_sentiment": {"type": "string", "enum": ["BULLISH", "BEARISH", "NEUTRAL", "MIXED"]},
                "net_buying_selling": {"type": "string"},
                "notable_transactions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "insider": {"type": "string"},
                            "transaction": {"type": "string"},
                            "interpretation": {"type": "string"},
                        },
                    },
                },
                "summary": {"type": "string"},
            },
            "required": ["overall_sentiment", "summary"],
        },
        "institutional_signal": {
            "type": "object",
            "properties": {
                "concentration": {"type": "string"},
                "recent_changes": {"type": "string"},
                "summary": {"type": "string"},
            },
            "required": ["summary"],
        },
        "short_interest_signal": {
            "type": "object",
            "properties": {
                "interpretation": {"type": "string"},
                "summary": {"type": "string"},
            },
            "required": ["summary"],
        },
        "overall_sentiment_score": {
            "type": "string",
            "enum": ["STRONGLY_BULLISH", "BULLISH", "NEUTRAL", "BEARISH", "STRONGLY_BEARISH"],
        },
        "key_sentiment_themes": {
            "type": "array",
            "items": {"type": "string"},
        },
        "edge": {"type": "string"},
    },
    "required": ["insider_signal", "institutional_signal", "overall_sentiment_score", "key_sentiment_themes"],
}


def _format_insider_trades(trades: list[dict]) -> str:
    if not trades:
        return "No insider transaction data available."
    lines = []
    for t in trades[:15]:
        name = t.get("Insider", t.get("insider", "Unknown"))
        relation = t.get("Relationship", t.get("relation", ""))
        txn_type = t.get("Transaction", t.get("transaction", ""))
        shares = t.get("Shares", t.get("shares", ""))
        value = t.get("Value", t.get("value", ""))
        date = t.get("Start Date", t.get("date", ""))
        lines.append(f"  {date}: {name} ({relation}) — {txn_type} {shares} shares @ ${value}")
    return "\n".join(lines)


def _format_institutions(institutions: list[dict]) -> str:
    if not institutions:
        return "No institutional holder data available."
    lines = []
    for inst in institutions[:10]:
        holder = inst.get("Holder", inst.get("holder", "Unknown"))
        shares = inst.get("Shares", inst.get("shares", ""))
        pct = inst.get("% Out", inst.get("pct_held", ""))
        lines.append(f"  {holder}: {shares} shares ({pct}%)")
    return "\n".join(lines)


class SentimentAgent(AgentBase):
    name = "SentimentAgent"

    async def execute(self, context: AgentContext) -> AgentContext:
        md = context.market_data or {}
        ticker = context.ticker
        citations: list[dict] = []

        insider_trades = md.get("insider_trades", [])
        institutions = md.get("institutional_holders", [])
        short_interest = md.get("short_interest", {})

        await self._emit("PROGRESS", "Processing insider trading data", progress_pct=30)

        insider_text = _format_insider_trades(insider_trades)
        institution_text = _format_institutions(institutions)

        # Citation for insider trades
        if insider_trades:
            citations.append(CitationDict(
                source="YFINANCE",
                citation_key=f"sent_insiders_{ticker.lower()}",
                excerpt=insider_text[:400],
                claim_summary=f"Insider trading activity for {ticker} — recent transactions by insiders",
                url=f"https://finance.yahoo.com/quote/{ticker}/insider-transactions",
                section_ref="Insider Transactions",
            ).__dict__)

        if institutions:
            citations.append(CitationDict(
                source="YFINANCE",
                citation_key=f"sent_institutions_{ticker.lower()}",
                excerpt=institution_text[:400],
                claim_summary=f"Top institutional holders of {ticker}",
                url=f"https://finance.yahoo.com/quote/{ticker}/holders",
                section_ref="Institutional Holders",
            ).__dict__)

        await self._emit("PROGRESS", "Analyzing sentiment signals with Claude", progress_pct=60)

        fund = md.get("fundamentals", {})
        prompt = f"""You are a senior equity research analyst specializing in alternative data and market sentiment.

Company: {context.company_name} ({ticker})
Sector: {fund.get('sector', 'Unknown')}
Current price: ${fund.get('current_price', 'Unknown')}
52-week range: ${fund.get('fifty_two_week_low', 'N/A')} – ${fund.get('fifty_two_week_high', 'N/A')}

INSIDER TRANSACTIONS (most recent 15):
{insider_text}

TOP INSTITUTIONAL HOLDERS:
{institution_text}

SHORT INTEREST DATA:
{short_interest if short_interest else "Limited short interest data available via yfinance."}

Analyze these alternative data signals and provide:
1. Insider sentiment — what are insiders signaling through their buying/selling behavior?
2. Institutional positioning — concentration, notable changes
3. Short interest interpretation — what does it tell us about conviction?
4. Overall sentiment score and 2-3 key actionable themes
5. Any "edge" — information or interpretation that the market may be mispricing

Be specific and analytical. Flag if data is insufficient for a strong conclusion."""

        result = await self.llm.structured(
            prompt=prompt,
            output_schema=_OUTPUT_SCHEMA,
            model=settings.CLAUDE_SONNET_MODEL,
            max_tokens=2048,
        )

        context.sentiment = result
        context.citations.extend(citations)
        logger.info("SentimentAgent complete", ticker=ticker, sentiment=result.get("overall_sentiment_score"))
        return context
