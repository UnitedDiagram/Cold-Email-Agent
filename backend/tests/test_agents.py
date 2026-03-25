"""
Unit tests for agent components.
These test the pure Python logic (valuation math, parsers) without live API calls.
"""
import pytest
from app.agents.valuation import _dcf_model
from app.data_sources.parsers import parse_html_filing, truncate_for_llm
from app.utils.citation_builder import CitationBuilder
import uuid


def test_dcf_model_basic():
    result = _dcf_model(
        free_cash_flow=1_000_000,
        revenue_growth_rate=0.08,
        wacc=0.10,
        terminal_growth_rate=0.025,
        years=5,
        shares_outstanding=1_000_000,
        net_debt=0,
    )
    assert result["implied_price_per_share"] > 0
    assert result["bear_case_price"] < result["implied_price_per_share"]
    assert result["bull_case_price"] > result["implied_price_per_share"]
    assert len(result["projected_fcf_5yr"]) == 5
    # FCF should grow each year at growth_rate
    for i in range(1, 5):
        assert result["projected_fcf_5yr"][i] > result["projected_fcf_5yr"][i-1]


def test_dcf_model_with_debt():
    no_debt = _dcf_model(1_000_000, 0.08, 0.10, 0.025, shares_outstanding=1_000_000, net_debt=0)
    with_debt = _dcf_model(1_000_000, 0.08, 0.10, 0.025, shares_outstanding=1_000_000, net_debt=5_000_000)
    assert no_debt["implied_price_per_share"] > with_debt["implied_price_per_share"]


def test_parse_html_filing_empty():
    result = parse_html_filing("<html><body></body></html>")
    assert isinstance(result, dict)


def test_parse_html_filing_with_sections():
    html = """
    <html><body>
    <p>Item 1A. Risk Factors</p>
    <p>The company faces significant competitive risks including market saturation.</p>
    <p>Item 7. Management Discussion and Analysis</p>
    <p>Revenue grew 12% year over year driven by cloud segment expansion.</p>
    </body></html>
    """
    result = parse_html_filing(html)
    assert "risk_factors" in result or "mda" in result


def test_truncate_for_llm():
    text = "A" * 5000
    result = truncate_for_llm(text, 3000)
    assert len(result) <= 3020  # allow small buffer for "[truncated]"
    assert "[truncated]" in result


def test_truncate_short_text():
    text = "Short text."
    result = truncate_for_llm(text, 3000)
    assert result == text


def test_citation_builder_deduplication():
    builder = CitationBuilder()
    report_id = uuid.uuid4()
    tenant_id = uuid.uuid4()
    section_id = uuid.uuid4()

    c_data = {
        "source": "SEC_EDGAR",
        "citation_key": "test_key_1",
        "excerpt": "This is a test excerpt",
        "claim_summary": "Test claim",
        "url": "https://example.com/filing",
    }

    r1 = builder.add(section_id, report_id, tenant_id, c_data)
    r2 = builder.add(section_id, report_id, tenant_id, c_data)  # duplicate

    assert r1 is not None
    assert r2 is None  # deduplicated
    assert len(builder.build()) == 1


def test_citation_builder_different_excerpts():
    builder = CitationBuilder()
    report_id = uuid.uuid4()
    tenant_id = uuid.uuid4()
    section_id = uuid.uuid4()

    r1 = builder.add(section_id, report_id, tenant_id, {
        "source": "SEC_EDGAR", "citation_key": "k1",
        "excerpt": "Excerpt one", "claim_summary": "Claim 1",
        "url": "https://example.com/a",
    })
    r2 = builder.add(section_id, report_id, tenant_id, {
        "source": "SEC_EDGAR", "citation_key": "k2",
        "excerpt": "Excerpt two", "claim_summary": "Claim 2",
        "url": "https://example.com/b",
    })

    assert r1 is not None
    assert r2 is not None
    assert len(builder.build()) == 2
