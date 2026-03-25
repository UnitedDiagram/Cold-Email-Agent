"""
RAG Embedder
Chunks approved report sections and upserts into ChromaDB.
Uses sentence-transformers for embeddings (local, no API cost).
"""

import asyncio
import hashlib
import uuid
from functools import partial
from typing import Optional

import structlog
from sentence_transformers import SentenceTransformer

from app.rag.chroma_client import get_or_create_collection

logger = structlog.get_logger()

_model: Optional[SentenceTransformer] = None
_MODEL_NAME = "all-MiniLM-L6-v2"  # fast, 384-dim, good quality
CHUNK_SIZE = 512
CHUNK_OVERLAP = 64


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)
    return _model


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping chunks by word count."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        start += chunk_size - overlap
    return chunks


def _embed(texts: list[str]) -> list[list[float]]:
    model = _get_model()
    embeddings = model.encode(texts, show_progress_bar=False)
    return [e.tolist() for e in embeddings]


async def ingest_report(report_id: str, tenant_id: str) -> None:
    """
    Ingest an approved report's sections into ChromaDB.
    Called after analyst approves a report.
    """
    from app.db.session import AsyncSessionLocal
    from app.db.models import ReportSection, Citation
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(ReportSection)
            .where(
                ReportSection.report_id == uuid.UUID(report_id),
                ReportSection.tenant_id == uuid.UUID(tenant_id),
            )
            .options(selectinload(ReportSection.citations))
        )
        sections = result.scalars().all()

    if not sections:
        logger.warning("No sections found for RAG ingestion", report_id=report_id)
        return

    collection = await get_or_create_collection(tenant_id)
    loop = asyncio.get_running_loop()

    all_ids = []
    all_embeddings = []
    all_documents = []
    all_metadatas = []

    for section in sections:
        chunks = _chunk_text(section.content)
        for i, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{report_id}::{section.section_key}::{i}".encode()
            ).hexdigest()

            embeddings = await loop.run_in_executor(None, partial(_embed, [chunk]))

            all_ids.append(chunk_id)
            all_embeddings.append(embeddings[0])
            all_documents.append(chunk)
            all_metadatas.append({
                "report_id": report_id,
                "tenant_id": tenant_id,
                "section_key": section.section_key,
                "section_title": section.title,
                "agent_source": section.agent_source,
                "chunk_index": i,
            })

    if all_ids:
        await collection.upsert(
            ids=all_ids,
            embeddings=all_embeddings,
            documents=all_documents,
            metadatas=all_metadatas,
        )
        logger.info("RAG ingestion complete", report_id=report_id, chunks=len(all_ids))
