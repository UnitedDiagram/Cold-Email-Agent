"""
yfinance wrapper.

yfinance is a synchronous library; we run it in a thread-pool executor
to avoid blocking the async event loop.
"""

import asyncio
from typing import Any
from functools import partial

import yfinance as yf
import structlog

logger = structlog.get_logger()


def _get_ticker_data(ticker: str) -> dict[str, Any]:
    t = yf.Ticker(ticker)

    info = {}
    try:
        info = t.info or {}
    except Exception as e:
        logger.warning("yfinance info failed", ticker=ticker, error=str(e))

    # Price history — 3 years
    hist_df = None
    try:
        hist_df = t.history(period="3y")
    except Exception as e:
        logger.warning("yfinance history failed", ticker=ticker, error=str(e))

    price_history = []
    if hist_df is not None and not hist_df.empty:
        for dt, row in hist_df.iterrows():
            price_history.append({
                "date": str(dt.date()),
                "open": round(float(row.get("Open", 0)), 4),
                "high": round(float(row.get("High", 0)), 4),
                "low": round(float(row.get("Low", 0)), 4),
                "close": round(float(row.get("Close", 0)), 4),
                "volume": int(row.get("Volume", 0)),
            })

    # Financial statements
    def _df_to_records(df) -> list[dict]:
        if df is None or df.empty:
            return []
        return [
            {"metric": str(idx), **{str(col): _safe_float(val) for col, val in row.items()}}
            for idx, row in df.iterrows()
        ]

    income_stmt = []
    balance_sheet = []
    cash_flow = []
    try:
        income_stmt = _df_to_records(t.income_stmt)
    except Exception:
        pass
    try:
        balance_sheet = _df_to_records(t.balance_sheet)
    except Exception:
        pass
    try:
        cash_flow = _df_to_records(t.cashflow)
    except Exception:
        pass

    # Insider transactions
    insider_trades = []
    try:
        insiders = t.insider_transactions
        if insiders is not None and not insiders.empty:
            insider_trades = insiders.head(30).to_dict("records")
    except Exception:
        pass

    # Institutional holders
    institutions = []
    try:
        inst = t.institutional_holders
        if inst is not None and not inst.empty:
            institutions = inst.head(20).to_dict("records")
    except Exception:
        pass

    # Short interest (not always available)
    short_interest = {}
    try:
        si = t.get_shares_full()
        if si is not None:
            short_interest = {"note": "Short interest data via yfinance shares info"}
    except Exception:
        pass

    return {
        "ticker": ticker.upper(),
        "info": info,
        "price_history": price_history,
        "income_statement": income_stmt,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
        "insider_trades": insider_trades,
        "institutional_holders": institutions,
        "short_interest": short_interest,
    }


def _safe_float(val) -> Any:
    try:
        if val is None:
            return None
        return round(float(val), 4)
    except (TypeError, ValueError):
        return None


async def fetch_ticker(ticker: str) -> dict[str, Any]:
    """Async wrapper — runs yfinance in thread pool."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, partial(_get_ticker_data, ticker))
