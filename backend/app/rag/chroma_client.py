"""
ChromaDB client.
One collection per tenant: equibot_{tenant_id}
Tenant isolation is enforced via metadata filter on every query.
"""

import chromadb
import structlog

from app.config import settings

logger = structlog.get_logger()

_client: chromadb.AsyncHttpClient | None = None


async def get_client() -> chromadb.AsyncHttpClient:
    global _client
    if _client is None:
        _client = await chromadb.AsyncHttpClient(
            host=settings.CHROMA_HOST,
            port=settings.CHROMA_PORT,
        )
    return _client


def collection_name(tenant_id: str) -> str:
    # ChromaDB collection names must be 3-63 chars, alphanumeric + underscore/hyphen
    safe_id = tenant_id.replace("-", "")[:32]
    return f"equibot_{safe_id}"


async def get_or_create_collection(tenant_id: str) -> chromadb.Collection:
    client = await get_client()
    name = collection_name(tenant_id)
    try:
        return await client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )
    except Exception as e:
        logger.error("ChromaDB collection error", name=name, error=str(e))
        raise
