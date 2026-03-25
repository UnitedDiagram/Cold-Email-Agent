"""
PipelineOrchestrator
Sequences the 6 agents, persists incremental results to the DB,
and updates report status throughout the pipeline.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import (
    AgentContext,
    MarketDataAgent,
    ValuationAgent,
    RegulatoryAgent,
    SentimentAgent,
    WriterAgent,
    EditorAgent,
)
from app.core.events import EventBus
from app.db.models import Report, ReportStatus, ReportSection, Citation, PipelineEvent
from app.db.session import AsyncSessionLocal
from app.llm.client import LLMClient
from app.utils.citation_builder import CitationBuilder

logger = structlog.get_logger()

PIPELINE = [
    MarketDataAgent,
    ValuationAgent,
    RegulatoryAgent,
    SentimentAgent,
    WriterAgent,
    EditorAgent,
]

# Section key → agent source mapping
AGENT_SECTION_MAP = {
    "executive_summary": "EditorAgent",
    "company_overview": "WriterAgent",
    "financial_performance": "WriterAgent",
    "valuation_analysis": "ValuationAgent",
    "risk_assessment": "RegulatoryAgent",
    "sentiment_positioning": "SentimentAgent",
    "investment_thesis": "EditorAgent",
    "appendix_data": "WriterAgent",
}


class PipelineOrchestrator:
    def __init__(
        self,
        db: AsyncSession,
        event_bus: EventBus,
        llm_client: LLMClient,
        rag_retriever,
    ):
        self.db = db
        self.event_bus = event_bus
        self.llm_client = llm_client
        self.rag_retriever = rag_retriever

    async def run(
        self,
        report_id: str,
        tenant_id: str,
        ticker: str,
        company_name: str,
    ) -> None:
        """Main pipeline entry point. Called as a background task."""
        logger.info("Pipeline starting", report_id=report_id, ticker=ticker)

        # Use a fresh session for the background task (not the request session)
        async with AsyncSessionLocal() as db:
            try:
                await self._set_status(db, report_id, ReportStatus.IN_PROGRESS, started=True)

                context = AgentContext(
                    report_id=report_id,
                    tenant_id=tenant_id,
                    ticker=ticker,
                    company_name=company_name,
                )

                # Inject RAG context before WriterAgent
                rag_context = []
                try:
                    rag_context = await self.rag_retriever.retrieve(
                        query=f"equity research {company_name} {ticker}",
                        tenant_id=tenant_id,
                        top_k=3,
                    )
                except Exception as e:
                    logger.warning("RAG retrieval failed", error=str(e))

                for i, AgentClass in enumerate(PIPELINE):
                    # Inject RAG context right before WriterAgent
                    if AgentClass == WriterAgent and rag_context:
                        context.rag_context = rag_context

                    agent = AgentClass(
                        db=db,
                        event_bus=self.event_bus,
                        llm_client=self.llm_client,
                        rag_retriever=self.rag_retriever,
                    )

                    await self._update_current_agent(db, report_id, AgentClass.name)
                    context = await agent.run(context)

                    # Persist incremental results after each agent
                    await self._persist_event(db, report_id, tenant_id, AgentClass.name, "COMPLETED", "Agent completed successfully")
                    await db.commit()

                # Finalize: persist sections, citations, update status
                await self._finalize(db, report_id, tenant_id, context)
                await self._set_status(db, report_id, ReportStatus.UNDER_REVIEW,
                                       review_requested_at=datetime.now(timezone.utc))

                await self.event_bus.publish(
                    report_id=report_id,
                    agent_name="Orchestrator",
                    event_type="PIPELINE_COMPLETE",
                    message="Report ready for analyst review",
                    progress_pct=100,
                )
                await self.event_bus.close(report_id)

                logger.info("Pipeline complete", report_id=report_id, ticker=ticker)

            except Exception as e:
                logger.error("Pipeline failed", report_id=report_id, error=str(e), exc_info=True)
                await self._set_status(db, report_id, ReportStatus.PENDING, error=str(e))
                await self.event_bus.publish(
                    report_id=report_id,
                    agent_name="Orchestrator",
                    event_type="PIPELINE_FAILED",
                    message=f"Pipeline failed: {str(e)}",
                )
                await self.event_bus.close(report_id)

    async def _set_status(
        self,
        db: AsyncSession,
        report_id: str,
        status: ReportStatus,
        started: bool = False,
        error: Optional[str] = None,
        review_requested_at: Optional[datetime] = None,
    ) -> None:
        result = await db.execute(select(Report).where(Report.id == uuid.UUID(report_id)))
        report = result.scalar_one_or_none()
        if report:
            report.status = status
            if started:
                report.pipeline_started_at = datetime.now(timezone.utc)
            if error:
                report.error_message = error
            if review_requested_at:
                report.review_requested_at = review_requested_at
                report.pipeline_completed_at = datetime.now(timezone.utc)
            report.updated_at = datetime.now(timezone.utc)
            await db.commit()

    async def _update_current_agent(self, db: AsyncSession, report_id: str, agent_name: str) -> None:
        result = await db.execute(select(Report).where(Report.id == uuid.UUID(report_id)))
        report = result.scalar_one_or_none()
        if report:
            report.current_agent = agent_name
            await db.commit()

    async def _persist_event(
        self,
        db: AsyncSession,
        report_id: str,
        tenant_id: str,
        agent_name: str,
        event_type: str,
        message: str,
    ) -> None:
        event = PipelineEvent(
            report_id=uuid.UUID(report_id),
            tenant_id=uuid.UUID(tenant_id),
            agent_name=agent_name,
            event_type=event_type,
            message=message,
        )
        db.add(event)

    async def _finalize(
        self,
        db: AsyncSession,
        report_id: str,
        tenant_id: str,
        context: AgentContext,
    ) -> None:
        """Persist all sections and citations from the final editor output."""
        report_uuid = uuid.UUID(report_id)
        tenant_uuid = uuid.UUID(tenant_id)

        # Use editor output sections if available, fall back to writer draft
        editor = context.editor_output or {}
        draft = context.writer_draft or {}

        sections_data = editor.get("sections") or draft.get("sections") or []

        # Build citation lookup by key
        citation_lookup: dict[str, dict] = {
            c["citation_key"]: c for c in context.citations
        }

        citation_builder = CitationBuilder()

        for idx, section in enumerate(sections_data):
            section_key = section.get("section_key") or f"section_{idx}"
            content = section.get("content", "")

            # Create DB section record
            db_section = ReportSection(
                report_id=report_uuid,
                tenant_id=tenant_uuid,
                section_key=section_key,
                title=section.get("title", f"Section {idx + 1}"),
                content=content,
                order_index=idx,
                agent_source=AGENT_SECTION_MAP.get(section_key, "WriterAgent"),
                word_count=section.get("word_count", len(content.split())),
            )
            db.add(db_section)
            await db.flush()  # get the section ID

            # Find citation keys referenced in this section's content
            import re
            cited_keys = re.findall(r"\[\^([^\]]+)\]", content)
            for key in set(cited_keys):
                if key in citation_lookup:
                    c = citation_lookup[key]
                    citation_builder.add(
                        section_id=db_section.id,
                        report_id=report_uuid,
                        tenant_id=tenant_uuid,
                        citation_data=c,
                    )

        # Bulk insert citations
        for citation_record in citation_builder.build():
            db.add(citation_record)

        # Store final recommendation in report metadata (as a JSON payload in pipeline event)
        final_rec = editor.get("final_recommendation") or draft.get("recommendation", "HOLD")
        final_pt = editor.get("final_price_target") or draft.get("price_target")
        edge = editor.get("actionable_edge", "")

        event = PipelineEvent(
            report_id=report_uuid,
            tenant_id=tenant_uuid,
            agent_name="Orchestrator",
            event_type="FINALIZED",
            message=f"Report finalized: {final_rec} @ ${final_pt}",
            payload={
                "recommendation": final_rec,
                "price_target": final_pt,
                "actionable_edge": edge,
                "conviction_level": editor.get("conviction_level", "MEDIUM"),
                "thesis_drift_signals": editor.get("thesis_drift_signals", []),
                "mispriced_assumptions": [
                    m.get("assumption") for m in editor.get("mispriced_assumptions", [])
                ],
            },
        )
        db.add(event)
        await db.commit()
