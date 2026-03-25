export type ReportStatus =
  | "PENDING"
  | "IN_PROGRESS"
  | "DRAFT"
  | "UNDER_REVIEW"
  | "APPROVED"
  | "REJECTED";

export type Recommendation = "BUY" | "HOLD" | "SELL" | "STRONG_BUY" | "STRONG_SELL";

export interface Citation {
  id: string;
  source: "SEC_EDGAR" | "YFINANCE" | "RAG_MEMORY";
  url: string | null;
  section_ref: string | null;
  excerpt: string;
  citation_key: string;
  claim_summary: string;
  filing_type: string | null;
  filing_date: string | null;
  fiscal_year: number | null;
}

export interface ReportSection {
  id: string;
  section_key: string;
  title: string;
  content: string;
  order_index: number;
  agent_source: string;
  word_count: number;
  citations: Citation[];
}

export interface Report {
  id: string;
  ticker: string;
  company_name: string;
  status: ReportStatus;
  current_agent: string | null;
  pipeline_started_at: string | null;
  pipeline_completed_at: string | null;
  error_message: string | null;
  review_requested_at: string | null;
  review_completed_at: string | null;
  reviewer_notes: string | null;
  created_at: string;
  updated_at: string;
  sections: ReportSection[];
}

export interface ReportListItem {
  id: string;
  ticker: string;
  company_name: string;
  status: ReportStatus;
  current_agent: string | null;
  created_at: string;
  updated_at: string;
}
