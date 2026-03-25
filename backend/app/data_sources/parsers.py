"""
HTML/text parsers for SEC EDGAR filings.

Extracts named sections (Risk Factors, MD&A, Financial Statements)
from 10-K and 10-Q HTML filings using BeautifulSoup + regex heading detection.
"""

import re
from typing import Optional

from bs4 import BeautifulSoup


# Map of well-known 10-K section headings to canonical keys
SECTION_PATTERNS = {
    "business": [
        r"item\s*1[.\s]*business",
    ],
    "risk_factors": [
        r"item\s*1a[.\s]*risk\s*factors",
    ],
    "mda": [
        r"item\s*7[.\s]*management.{0,20}discussion",
        r"management.{0,20}discussion.{0,20}analysis",
    ],
    "quantitative_market_risk": [
        r"item\s*7a[.\s]*quantitative",
    ],
    "financial_statements": [
        r"item\s*8[.\s]*financial\s*statements",
    ],
    "legal_proceedings": [
        r"item\s*3[.\s]*legal\s*proceedings",
    ],
}


def _compile(patterns: list[str]) -> list[re.Pattern]:
    return [re.compile(p, re.IGNORECASE | re.DOTALL) for p in patterns]


_COMPILED = {key: _compile(pats) for key, pats in SECTION_PATTERNS.items()}


def parse_html_filing(html: str) -> dict[str, str]:
    """
    Parse a 10-K/10-Q HTML filing and extract sections by heading.
    Returns a dict mapping section_key → raw text content.
    Strips HTML tags from extracted text.
    """
    soup = BeautifulSoup(html, "lxml")

    # Remove script/style noise
    for tag in soup(["script", "style", "ix:header", "xbrl"]):
        tag.decompose()

    full_text = soup.get_text(separator="\n")
    # Collapse excessive whitespace
    full_text = re.sub(r"\n{3,}", "\n\n", full_text)
    full_text = re.sub(r" {2,}", " ", full_text)

    return _extract_sections(full_text)


def _extract_sections(text: str) -> dict[str, str]:
    """
    Walk through the text and identify section boundaries by heading pattern.
    Each section ends where the next one begins.
    Returns up to 4000 chars per section to keep LLM context manageable.
    """
    lines = text.split("\n")
    section_starts: list[tuple[int, str]] = []  # (line_index, section_key)

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or len(stripped) > 120:
            continue
        for key, patterns in _COMPILED.items():
            if any(p.search(stripped) for p in patterns):
                section_starts.append((i, key))
                break

    sections: dict[str, str] = {}
    for idx, (start_line, key) in enumerate(section_starts):
        end_line = section_starts[idx + 1][0] if idx + 1 < len(section_starts) else len(lines)
        content = "\n".join(lines[start_line:end_line]).strip()
        # Limit to 4000 chars to keep LLM token budget manageable
        sections[key] = content[:4000]

    return sections


def extract_text_from_html(html: str) -> str:
    """Strip all HTML, return plain text."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def truncate_for_llm(text: str, max_chars: int = 3000) -> str:
    """Truncate text to fit LLM context, preserving sentence boundaries."""
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    last_period = truncated.rfind(".")
    if last_period > max_chars * 0.8:
        return truncated[:last_period + 1] + " [truncated]"
    return truncated + " [truncated]"
