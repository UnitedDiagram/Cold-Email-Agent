"""
ValuationAgent
Runs deterministic DCF and comparable company models in Python (no LLM for math).
LLM is used only to narrate assumptions and interpret the outputs.
"""

import math
from typing import Optional

import structlog

from app.agents.base import AgentBase, AgentContext, CitationDict
from app.config import settings

logger = structlog.get_logger()

# GICS sector peer sets (simplified — expand in production)
SECTOR_PEERS: dict[str, list[str]] = {
    "Technology": ["MSFT", "GOOGL", "META", "AMZN", "NVDA"],
    "Financial Services": ["JPM", "BAC", "WFC", "GS", "MS"],
    "Healthcare": ["JNJ", "UNH", "PFE", "ABBV", "MRK"],
    "Consumer Cyclical": ["AMZN", "TSLA", "HD", "NKE", "MCD"],
    "Consumer Defensive": ["WMT", "PG", "KO", "PEP", "COST"],
    "Industrials": ["GE", "HON", "CAT", "BA", "MMM"],
    "Energy": ["XOM", "CVX", "COP", "SLB", "EOG"],
    "Utilities": ["NEE", "DUK", "SO", "AEP", "SRE"],
    "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "CMCSA"],
    "Materials": ["LIN", "APD", "ECL", "FCX", "NEM"],
    "Real Estate": ["AMT", "PLD", "CCI", "EQIX", "SPG"],
}


def _safe(val, default=0.0) -> float:
    try:
        return float(val) if val is not None else default
    except (TypeError, ValueError):
        return default


def _dcf_model(
    free_cash_flow: float,
    revenue_growth_rate: float,
    wacc: float,
    terminal_growth_rate: float,
    years: int = 5,
    shares_outstanding: float = 1.0,
    net_debt: float = 0.0,
) -> dict:
    """
    5-year DCF with terminal value via Gordon Growth Model.
    All inputs are decimals (e.g., 0.10 for 10%).
    """
    # Project FCFs
    projected_fcf = []
    cf = free_cash_flow
    for _ in range(years):
        cf *= (1 + revenue_growth_rate)
        projected_fcf.append(round(cf, 2))

    # Discount
    pv_fcfs = sum(cf / ((1 + wacc) ** (i + 1)) for i, cf in enumerate(projected_fcf))

    # Terminal value
    terminal_value = projected_fcf[-1] * (1 + terminal_growth_rate) / max(wacc - terminal_growth_rate, 0.001)
    pv_terminal = terminal_value / ((1 + wacc) ** years)

    enterprise_value = pv_fcfs + pv_terminal
    equity_value = enterprise_value - net_debt
    price_per_share = equity_value / shares_outstanding if shares_outstanding > 0 else 0

    # Sensitivity: bear (-2% growth), bull (+2% growth)
    def _sensitivity(growth_adj):
        fcf_adj = []
        cf_s = free_cash_flow
        for _ in range(years):
            cf_s *= (1 + revenue_growth_rate + growth_adj)
            fcf_adj.append(cf_s)
        pv_adj = sum(cf / ((1 + wacc) ** (i + 1)) for i, cf in enumerate(fcf_adj))
        tv_adj = fcf_adj[-1] * (1 + terminal_growth_rate) / max(wacc - terminal_growth_rate, 0.001)
        ev_adj = pv_adj + tv_adj / ((1 + wacc) ** years) - net_debt
        return round(ev_adj / shares_outstanding, 2) if shares_outstanding > 0 else 0

    return {
        "projected_fcf_5yr": [round(x, 2) for x in projected_fcf],
        "wacc": round(wacc, 4),
        "terminal_growth_rate": round(terminal_growth_rate, 4),
        "revenue_growth_rate": round(revenue_growth_rate, 4),
        "pv_fcfs": round(pv_fcfs, 2),
        "terminal_value": round(terminal_value, 2),
        "pv_terminal": round(pv_terminal, 2),
        "enterprise_value": round(enterprise_value, 2),
        "equity_value": round(equity_value, 2),
        "implied_price_per_share": round(price_per_share, 2),
        "bear_case_price": _sensitivity(-0.02),
        "bull_case_price": _sensitivity(0.02),
    }


class ValuationAgent(AgentBase):
    name = "ValuationAgent"

    async def execute(self, context: AgentContext) -> AgentContext:
        md = context.market_data or {}
        fund = md.get("fundamentals", {})
        ticker = context.ticker
        citations: list[dict] = []

        await self._emit("PROGRESS", "Building DCF model", progress_pct=20)

        # Extract inputs
        market_cap = _safe(fund.get("market_cap"))
        total_debt = _safe(fund.get("total_debt"))
        cash = _safe(fund.get("cash"))
        shares = _safe(fund.get("shares_outstanding"), 1.0)
        revenue = _safe(fund.get("revenue_ttm"))
        ebitda = _safe(fund.get("ebitda"))
        net_income = _safe(fund.get("net_income"))
        beta = _safe(fund.get("beta"), 1.0)
        current_price = _safe(fund.get("current_price"))

        # Estimate FCF from net_income + D&A proxy (use ebitda - est taxes as rough FCF)
        fcf_estimate = net_income if net_income and net_income > 0 else (ebitda * 0.6 if ebitda else revenue * 0.05)

        # WACC via CAPM
        risk_free_rate = 0.045   # ~10yr Treasury yield as of early 2026
        equity_risk_premium = 0.055
        cost_of_equity = risk_free_rate + beta * equity_risk_premium

        # Simple WACC (assume 30% debt/capital if debt exists)
        net_debt = total_debt - cash
        debt_ratio = 0.3 if net_debt > 0 else 0.0
        cost_of_debt_after_tax = 0.035  # approx
        wacc = (1 - debt_ratio) * cost_of_equity + debt_ratio * cost_of_debt_after_tax

        # Revenue growth rate — use 3yr avg from price history proxy or default
        growth_rate = 0.08  # conservative default

        terminal_growth = 0.025

        await self._emit("PROGRESS", "Running DCF calculation", progress_pct=40)

        dcf = _dcf_model(
            free_cash_flow=fcf_estimate,
            revenue_growth_rate=growth_rate,
            wacc=wacc,
            terminal_growth_rate=terminal_growth,
            years=5,
            shares_outstanding=shares,
            net_debt=net_debt,
        )

        # Add DCF citation
        citations.append(CitationDict(
            source="YFINANCE",
            citation_key=f"val_dcf_{ticker.lower()}",
            excerpt=f"FCF estimate: {fcf_estimate:,.0f}, WACC: {wacc:.1%}, Growth: {growth_rate:.1%}, "
                    f"Implied price: ${dcf['implied_price_per_share']:.2f}",
            claim_summary=f"DCF valuation for {ticker}: implied price ${dcf['implied_price_per_share']:.2f}/share",
            url=f"https://finance.yahoo.com/quote/{ticker}/financials",
        ).__dict__)

        await self._emit("PROGRESS", "Running comparable company analysis", progress_pct=60)

        # Comparable company analysis
        sector = fund.get("sector", "Technology")
        peers = SECTOR_PEERS.get(sector, SECTOR_PEERS["Technology"])
        # Remove the subject company from peers
        peers = [p for p in peers if p.upper() != ticker.upper()][:4]

        ev_ebitda_multiple = _safe(fund.get("ev_ebitda"), 15.0)
        pe_ratio = _safe(fund.get("pe_ratio"), 20.0)

        # Sector median multiples (simplified benchmarks)
        SECTOR_MEDIANS = {
            "Technology": {"ev_ebitda": 22, "pe": 28},
            "Financial Services": {"ev_ebitda": 12, "pe": 14},
            "Healthcare": {"ev_ebitda": 16, "pe": 20},
            "Consumer Cyclical": {"ev_ebitda": 14, "pe": 22},
            "Energy": {"ev_ebitda": 8, "pe": 12},
        }
        medians = SECTOR_MEDIANS.get(sector, {"ev_ebitda": 15, "pe": 18})

        comps = {
            "sector": sector,
            "peer_tickers": peers,
            "subject_ev_ebitda": round(ev_ebitda_multiple, 2),
            "subject_pe": round(pe_ratio, 2),
            "sector_median_ev_ebitda": medians["ev_ebitda"],
            "sector_median_pe": medians["pe"],
            "implied_price_ev_ebitda": round(
                (ebitda * medians["ev_ebitda"] + cash - total_debt) / shares, 2
            ) if ebitda and shares else None,
            "premium_discount_to_peers_pct": round(
                (ev_ebitda_multiple / medians["ev_ebitda"] - 1) * 100, 1
            ) if ev_ebitda_multiple else None,
        }

        citations.append(CitationDict(
            source="YFINANCE",
            citation_key=f"val_comps_{ticker.lower()}",
            excerpt=f"{ticker} EV/EBITDA: {ev_ebitda_multiple:.1f}x vs sector median {medians['ev_ebitda']}x. "
                    f"P/E: {pe_ratio:.1f}x vs sector median {medians['pe']}x",
            claim_summary=f"Comparable company analysis: {ticker} trades at {comps.get('premium_discount_to_peers_pct', 0):+.1f}% vs peers",
            url=f"https://finance.yahoo.com/quote/{ticker}",
        ).__dict__)

        await self._emit("PROGRESS", "Narrating valuation assumptions", progress_pct=80)

        # LLM narration of assumptions (prose only, not math)
        narration = await self._narrate_valuation(context, dcf, comps, current_price)

        context.valuation = {
            "dcf": dcf,
            "comps": comps,
            "inputs": {
                "free_cash_flow_estimate": round(fcf_estimate, 2),
                "wacc": round(wacc, 4),
                "beta": round(beta, 2),
                "risk_free_rate": risk_free_rate,
                "equity_risk_premium": equity_risk_premium,
                "revenue_growth_rate": growth_rate,
                "terminal_growth_rate": terminal_growth,
                "net_debt": round(net_debt, 2),
                "shares_outstanding": int(shares),
            },
            "current_price": round(current_price, 2),
            "upside_downside_pct": round((dcf["implied_price_per_share"] / current_price - 1) * 100, 1) if current_price else None,
            "narration": narration,
        }

        context.citations.extend(citations)
        logger.info("ValuationAgent complete", ticker=ticker, dcf_price=dcf["implied_price_per_share"])
        return context

    async def _narrate_valuation(self, context: AgentContext, dcf: dict, comps: dict, current_price: float) -> str:
        prompt = f"""You are a senior equity analyst. Briefly narrate (3-4 sentences) the key valuation assumptions and what they imply for {context.company_name} ({context.ticker}).

DCF result: implied price ${dcf['implied_price_per_share']:.2f} (bear: ${dcf['bear_case_price']:.2f}, bull: ${dcf['bull_case_price']:.2f})
Current price: ${current_price:.2f}
WACC: {dcf['wacc']:.1%}, Growth: {dcf['revenue_growth_rate']:.1%}, Terminal growth: {dcf['terminal_growth_rate']:.1%}
Comps: EV/EBITDA {comps['subject_ev_ebitda']}x vs sector median {comps['sector_median_ev_ebitda']}x

Focus on what the numbers mean for the investment thesis. Be direct and analytical."""

        try:
            return await self.llm.complete(prompt, model=settings.CLAUDE_SONNET_MODEL, max_tokens=300)
        except Exception:
            return f"DCF model implies ${dcf['implied_price_per_share']:.2f}/share based on {dcf['wacc']:.1%} WACC and {dcf['revenue_growth_rate']:.1%} growth."
