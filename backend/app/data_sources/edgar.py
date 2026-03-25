"""
SEC EDGAR async client.

Enforces SEC's 10 req/s rate limit via asyncio.Semaphore(8).
Requires User-Agent header per SEC policy.
"""

import asyncio
import re
from typing import Optional
from urllib.parse import quote

import httpx
import structlog

from app.config import settings

logger = structlog.get_logger()

_SEMAPHORE = asyncio.Semaphore(settings.EDGAR_RATE_LIMIT)
_BASE = "https://data.sec.gov"
_EFTS = "https://efts.sec.gov"
_ARCHIVES = "https://www.sec.gov"


def _headers() -> dict:
    return {
        "User-Agent": settings.EDGAR_USER_AGENT,
        "Accept-Encoding": "gzip, deflate",
        "Host": "data.sec.gov",
    }


async def _get(url: str, retries: int = 4, **kwargs) -> httpx.Response:
    """Rate-limited GET with exponential backoff."""
    async with _SEMAPHORE:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            for attempt in range(retries):
                try:
                    headers = _headers()
                    if "data.sec.gov" not in url and "efts.sec.gov" not in url:
                        headers["Host"] = "www.sec.gov"
                    resp = await client.get(url, headers=headers, **kwargs)
                    if resp.status_code == 429:
                        wait = 2 ** attempt
                        logger.warning("EDGAR rate limited", url=url, wait=wait)
                        await asyncio.sleep(wait)
                        continue
                    resp.raise_for_status()
                    return resp
                except httpx.HTTPStatusError as e:
                    if attempt == retries - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)
            raise RuntimeError(f"Failed to fetch {url} after {retries} retries")


async def get_cik(ticker: str) -> Optional[str]:
    """Resolve a ticker symbol to a zero-padded 10-digit CIK."""
    url = f"{_BASE}/submissions/CIK{ticker.upper()}.json"
    try:
        resp = await _get(url)
        data = resp.json()
        return str(data["cik"]).zfill(10)
    except Exception:
        # Fallback: search EDGAR full-text search
        search_url = (
            f"{_EFTS}/LATEST/search-index?q=%22{quote(ticker)}%22"
            f"&dateRange=custom&startdt=2020-01-01&forms=10-K"
        )
        try:
            resp2 = await _get(search_url)
            hits = resp2.json().get("hits", {}).get("hits", [])
            if hits:
                return str(hits[0]["_source"].get("period_of_report", "")).zfill(10)
        except Exception:
            pass
    return None


async def get_submissions(cik: str) -> dict:
    """Get the full submissions JSON for a company."""
    padded = cik.zfill(10)
    resp = await _get(f"{_BASE}/submissions/CIK{padded}.json")
    return resp.json()


async def get_filing_index(cik: str, accession_number: str) -> dict:
    """Get the filing index JSON for a specific accession number."""
    padded_cik = cik.zfill(10)
    acc_no_dashes = accession_number.replace("-", "")
    url = (
        f"{_ARCHIVES}/cgi-bin/browse-edgar"
        f"?action=getcompany&CIK={padded_cik}&type=10-K"
        f"&dateb=&owner=include&count=10&search_text="
    )
    resp = await _get(url)
    return {"raw_html": resp.text}


async def get_filing_document(url: str) -> str:
    """Download the raw text/HTML of a filing document."""
    resp = await _get(url)
    return resp.text


async def get_recent_filings(cik: str, filing_type: str = "10-K", count: int = 3) -> list[dict]:
    """
    Return a list of recent filings of a given type.
    Each item: {type, accession_number, filing_date, primary_document, document_url}
    """
    submissions = await get_submissions(cik)
    filings = submissions.get("filings", {}).get("recent", {})
    forms = filings.get("form", [])
    dates = filings.get("filingDate", [])
    acc_nos = filings.get("accessionNumber", [])
    primary_docs = filings.get("primaryDocument", [])

    results = []
    for i, form in enumerate(forms):
        if form == filing_type and len(results) < count:
            padded_cik = cik.zfill(10)
            acc_no = acc_nos[i]
            acc_path = acc_no.replace("-", "")
            doc = primary_docs[i]
            document_url = (
                f"{_ARCHIVES}/Archives/edgar/data/{int(padded_cik)}/{acc_path}/{doc}"
            )
            results.append({
                "type": form,
                "accession_number": acc_no,
                "filing_date": dates[i],
                "primary_document": doc,
                "document_url": document_url,
                "index_url": (
                    f"{_ARCHIVES}/Archives/edgar/data/{int(padded_cik)}/{acc_path}/{acc_no}-index.htm"
                ),
            })
    return results


async def fetch_full_filing(cik: str, filing_type: str = "10-K", count: int = 2) -> list[dict]:
    """
    Fetch full text of recent filings.
    Returns list of {type, filing_date, url, text}.
    """
    filings = await get_recent_filings(cik, filing_type, count)
    results = []
    for f in filings:
        try:
            text = await get_filing_document(f["document_url"])
            results.append({
                "type": f["type"],
                "filing_date": f["filing_date"],
                "url": f["document_url"],
                "text": text,
            })
        except Exception as e:
            logger.warning("Failed to fetch filing", url=f["document_url"], error=str(e))
    return results
