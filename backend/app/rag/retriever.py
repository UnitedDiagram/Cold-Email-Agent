"""
RagRetriever
Queries ChromaDB for relevant prior research chunks.
Always filters by tenant_id to prevent cross-tenant leakage.
"""

import asyncio
from functools import partial
from typing import Optional

import structlog

from app.rag.chroma_client import get_or_create_collection
from app.rag.embedder import _embed, _get_model

logger = structlog.get_logger()


class RagRetriever:
    async def retrieve(
        self,
        query: str,
        tenant_id: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Retrieve the top_k most relevant chunks for a query.
        Returns list of {content, metadata, distance} dicts.
        """
        try:
            collection = await get_or_create_collection(tenant_id)
            count = await collection.count()
            if count == 0:
                return []  # No prior research ingested yet

            loop = asyncio.get_running_loop()
            embeddings = await loop.run_in_executor(None, partial(_embed, [query]))

            results = await collection.query(
                query_embeddings=[embeddings[0]],
                n_results=min(top_k, count),
                where={"tenant_id": tenant_id},  # hard tenant filter
            )

            if not results or not results.get("documents"):
                return []

            docs = results["documents"][0]
            metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(docs)
            distances = results["distances"][0] if results.get("distances") else [1.0] * len(docs)

            return [
                {
                    "content": doc,
                    "metadata": meta,
                    "relevance_score": round(1 - dist, 4),  # cosine: 1=identical, 0=unrelated
                }
                for doc, meta, dist in zip(docs, metadatas, distances)
                if (1 - dist) > 0.3  # filter out low-relevance results
            ]

        except Exception as e:
            logger.warning("RAG retrieval failed", tenant_id=tenant_id, error=str(e))
            return []
