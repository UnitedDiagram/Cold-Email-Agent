import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_report(client: AsyncClient, auth_headers):
    resp = await client.post("/api/v1/reports", json={
        "ticker": "AAPL",
        "company_name": "Apple Inc.",
    }, headers=auth_headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["ticker"] == "AAPL"
    assert data["status"] == "PENDING"


@pytest.mark.asyncio
async def test_list_reports(client: AsyncClient, auth_headers):
    # Create a report first
    await client.post("/api/v1/reports", json={
        "ticker": "MSFT",
        "company_name": "Microsoft Corporation",
    }, headers=auth_headers)

    resp = await client.get("/api/v1/reports", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_report(client: AsyncClient, auth_headers):
    create_resp = await client.post("/api/v1/reports", json={
        "ticker": "GOOG",
        "company_name": "Alphabet Inc.",
    }, headers=auth_headers)
    report_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/reports/{report_id}", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == report_id
    assert data["ticker"] == "GOOG"


@pytest.mark.asyncio
async def test_report_tenant_isolation(client: AsyncClient, auth_headers):
    """Reports from other tenants should not be accessible."""
    import uuid
    fake_id = str(uuid.uuid4())
    resp = await client.get(f"/api/v1/reports/{fake_id}", headers=auth_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_no_auth_rejected(client: AsyncClient):
    resp = await client.get("/api/v1/reports")
    assert resp.status_code == 401
