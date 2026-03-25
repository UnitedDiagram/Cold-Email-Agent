export type AgentEventType =
  | "STARTED"
  | "PROGRESS"
  | "COMPLETED"
  | "FAILED"
  | "PIPELINE_COMPLETE"
  | "PIPELINE_FAILED"
  | "FINALIZED"
  | "connected"
  | "done"
  | "keepalive";

export interface PipelineEvent {
  id: string;
  report_id: string;
  agent_name: string;
  event_type: AgentEventType;
  message: string;
  progress_pct: number | null;
  payload: Record<string, unknown> | null;
  occurred_at: string;
}

export type AgentStatus = "pending" | "running" | "completed" | "failed";

export interface AgentState {
  name: string;
  status: AgentStatus;
  progress_pct: number;
  last_message: string;
  started_at: string | null;
  completed_at: string | null;
}

export const AGENT_ORDER = [
  "MarketDataAgent",
  "ValuationAgent",
  "RegulatoryAgent",
  "SentimentAgent",
  "WriterAgent",
  "EditorAgent",
];

export const AGENT_LABELS: Record<string, string> = {
  MarketDataAgent: "Market Data",
  ValuationAgent: "Valuation",
  RegulatoryAgent: "Regulatory",
  SentimentAgent: "Sentiment",
  WriterAgent: "Writer",
  EditorAgent: "Editor",
};

export const AGENT_DESCRIPTIONS: Record<string, string> = {
  MarketDataAgent: "Pulling SEC EDGAR filings & Yahoo Finance data",
  ValuationAgent: "Running DCF & comparable company models",
  RegulatoryAgent: "Scanning 10-K risk factors & MD&A",
  SentimentAgent: "Analyzing insider trades & institutional positioning",
  WriterAgent: "Synthesizing 30-50 page research report",
  EditorAgent: "Refining for high-signal insights & edge",
};
