"""
AgentBase and AgentContext — the spine of the EquiBot pipeline.

AgentContext is passed sequentially through all 6 agents.
Each agent reads prior outputs and appends its own.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.events import EventBus
    from app.llm.client import LLMClient
    from app.rag.retriever import RagRetriever


@dataclass
class CitationDict:
    """Provenance record produced by any agent."""
    source: str          # "SEC_EDGAR" | "YFINANCE" | "RAG_MEMORY"
    citation_key: str    # unique key referenced as [^key] in markdown
    excerpt: str         # verbatim cited text
    claim_summary: str   # one-sentence description of what was cited
    url: Optional[str] = None
    section_ref: Optional[str] = None
    filing_type: Optional[str] = None
    filing_date: Optional[str] = None
    fiscal_year: Optional[int] = None


@dataclass
class AgentContext:
    """
    Mutable context passed through the full pipeline.
    Each agent reads predecessors' outputs and appends its own.
    """
    report_id: str
    tenant_id: str
    ticker: str
    company_name: str

    # Agent outputs — populated sequentially
    market_data: Optional[dict] = None
    valuation: Optional[dict] = None
    regulatory: Optional[dict] = None
    sentiment: Optional[dict] = None
    writer_draft: Optional[dict] = None
    editor_output: Optional[dict] = None

    # Accumulated citations — grows with each agent
    citations: list[dict] = field(default_factory=list)

    # RAG context injected before WriterAgent
    rag_context: list[dict] = field(default_factory=list)

    # Per-run error tracking
    errors: list[str] = field(default_factory=list)


class AgentBase(ABC):
    name: str  # must be set on subclass

    def __init__(
        self,
        db,
        event_bus: "EventBus",
        llm_client: "LLMClient",
        rag_retriever: Optional["RagRetriever"] = None,
    ):
        self.db = db
        self.event_bus = event_bus
        self.llm = llm_client
        self.rag = rag_retriever
        self._current_report_id: Optional[str] = None

    async def run(self, context: AgentContext) -> AgentContext:
        self._current_report_id = context.report_id
        await self._emit("STARTED", f"{self.name} starting", progress_pct=0)
        try:
            result = await self.execute(context)
            await self._emit("COMPLETED", f"{self.name} finished", progress_pct=100)
            return result
        except Exception as e:
            await self._emit("FAILED", f"{self.name} failed: {e}")
            context.errors.append(f"{self.name}: {str(e)}")
            raise

    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentContext:
        """Core agent logic. Mutate context and return it."""
        ...

    async def _emit(
        self,
        event_type: str,
        message: str,
        progress_pct: Optional[int] = None,
        payload: Optional[dict] = None,
    ) -> None:
        if self._current_report_id and self.event_bus:
            await self.event_bus.publish(
                report_id=self._current_report_id,
                agent_name=self.name,
                event_type=event_type,
                message=message,
                progress_pct=progress_pct,
                payload=payload,
            )
