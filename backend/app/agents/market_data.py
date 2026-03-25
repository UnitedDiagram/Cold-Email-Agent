"""
MarketDataAgent
Pulls SEC EDGAR filings + yfinance data.
No LLM used for core data fetching; LLM used only for brief narration.
All data points include citation provenance.
"""

import structlog

from app.agents.base import AgentBase, AgentContext, CitationDict
from app.data_sources import edgar, yfinance_client
from app.data_sources.parsers import parse_html_filing, truncate_for_llm

logger = structlog.get_logger()


class MarketDataAgent(AgentBase):
    name = "MarketDataAgent"

    async def execute(self, context: AgentContext) -> AgentContext:
        ticker = context.ticker
        citations: list[dict] = []

        await self._emit("PROGRESS", "Resolving CIK from SEC EDGAR", progress_pct=10)

        # 1. Resolve CIK
        cik = await edgar.get_cik(ticker)
        if not cik:
            raise ValueError(f"Could not resolve CIK for ticker {ticker}")

        await self._emit("PROGRESS", f"CIK resolved: {cik}", progress_pct=20)

        # 2. Fetch filings
        filings_data = []
        for filing_type, count in [("10-K", 2), ("10-Q", 3), ("8-K", 2)]:
            await self._emit("PROGRESS", f"Fetching {filing_type} filings", progress_pct=30)
            try:
                raw_filings = await edgar.fetch_full_filing(cik, filing_type, count)
                for f in raw_filings:
                    sections = parse_html_filing(f["text"])
                    filing_record = {
                        "type": f["type"],
                        "date": f["filing_date"],
                        "url": f["url"],
                        "sections": sections,
                    }
                    filings_data.append(filing_record)

                    # Create citations for each section found
                    for section_key, section_text in sections.items():
                        if section_text:
                            key = f"edgar_{filing_type.lower()}_{f['filing_date']}_{section_key}"
                            citations.append(CitationDict(
                                source="SEC_EDGAR",
                                citation_key=key,
                                excerpt=truncate_for_llm(section_text, 300),
                                claim_summary=f"{filing_type} {section_key.replace('_', ' ')} from filing dated {f['filing_date']}",
                                url=f["url"],
                                section_ref=f"{filing_type} — {section_key.replace('_', ' ').title()}",
                                filing_type=filing_type,
                                filing_date=f["filing_date"],
                            ).__dict__)
            except Exception as e:
                logger.warning("Failed to fetch filing", filing_type=filing_type, error=str(e))

        await self._emit("PROGRESS", "Fetching market data from Yahoo Finance", progress_pct=60)

        # 3. yfinance data
        yf_data = {}
        try:
            yf_data = await yfinance_client.fetch_ticker(ticker)

            info = yf_data.get("info", {})
            citations.append(CitationDict(
                source="YFINANCE",
                citation_key=f"yf_fundamentals_{ticker.lower()}",
                excerpt=f"Market cap: {info.get('marketCap')}, P/E: {info.get('trailingPE')}, "
                        f"Revenue TTM: {info.get('totalRevenue')}, EBITDA: {info.get('ebitda')}",
                claim_summary=f"Key financial metrics for {ticker} from Yahoo Finance",
                url=f"https://finance.yahoo.com/quote/{ticker}",
            ).__dict__)
        except Exception as e:
            logger.warning("yfinance fetch failed", ticker=ticker, error=str(e))

        await self._emit("PROGRESS", "Structuring market data output", progress_pct=90)

        # 4. Build structured output
        info = yf_data.get("info", {})
        context.market_data = {
            "cik": cik,
            "ticker": ticker,
            "company_name": context.company_name,
            "filings": filings_data,
            "price_history": yf_data.get("price_history", [])[-252:],  # last ~1 year of daily prices
            "fundamentals": {
                "market_cap": info.get("marketCap"),
                "revenue_ttm": info.get("totalRevenue"),
                "ebitda": info.get("ebitda"),
                "net_income": info.get("netIncomeToCommon"),
                "total_debt": info.get("totalDebt"),
                "cash": info.get("totalCash"),
                "shares_outstanding": info.get("sharesOutstanding"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "ev_ebitda": info.get("enterpriseToEbitda"),
                "price_to_book": info.get("priceToBook"),
                "beta": info.get("beta"),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
                "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
            },
            "income_statement": yf_data.get("income_statement", [])[:8],
            "balance_sheet": yf_data.get("balance_sheet", [])[:8],
            "cash_flow": yf_data.get("cash_flow", [])[:8],
        }

        # Append citations to context
        context.citations.extend(citations)

        logger.info("MarketDataAgent complete", ticker=ticker, filings=len(filings_data), citations=len(citations))
        return context
