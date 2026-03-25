import { useParams } from "react-router-dom";
import { useMemo } from "react";
import { useReport } from "../hooks/useReport";
import { useSSE } from "../hooks/useSSE";
import { StatusBadge } from "../components/dashboard/StatusBadge";
import { AgentStatusPanel } from "../components/pipeline/AgentStatusPanel";
import { ReportSection } from "../components/report/ReportSection";
import { TableOfContents } from "../components/report/TableOfContents";
import type { Citation } from "../types/report";

export function ReportViewerPage() {
  const { id } = useParams<{ id: string }>();
  const { report, loading } = useReport(id);

  // Connect to SSE if pipeline is running
  const shouldStream = report?.status === "IN_PROGRESS" || report?.status === "PENDING";
  useSSE(shouldStream && id ? id : null);

  // Build citation map for O(1) lookup in tooltips
  const citationMap = useMemo(() => {
    const map = new Map<string, Citation>();
    report?.sections?.forEach((s) =>
      s.citations?.forEach((c) => map.set(c.citation_key, c))
    );
    return map;
  }, [report?.sections]);

  if (loading && !report) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-400 text-sm">
        Loading report...
      </div>
    );
  }

  if (!report) {
    return (
      <div className="flex items-center justify-center h-64 text-red-400 text-sm">
        Report not found
      </div>
    );
  }

  const isActive = ["PENDING", "IN_PROGRESS"].includes(report.status);

  return (
    <div>
      {/* Header */}
      <div className="mb-6 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <h1 className="text-2xl font-bold text-gray-900">
              {report.company_name}
            </h1>
            <span className="font-mono text-lg font-semibold text-gray-500">{report.ticker}</span>
            <StatusBadge status={report.status} />
          </div>
          <p className="text-sm text-gray-500">
            {report.sections.length} sections · {report.sections.reduce((s, r) => s + r.word_count, 0).toLocaleString()} words · {citationMap.size} citations
          </p>
        </div>
        {report.status === "UNDER_REVIEW" && (
          <a
            href={`/reports/${report.id}/review`}
            className="px-4 py-2 bg-orange-600 text-white text-sm font-medium rounded-lg hover:bg-orange-700 transition-colors"
          >
            Review & Sign Off →
          </a>
        )}
      </div>

      <div className="flex gap-6">
        {/* Left: ToC */}
        {report.sections.length > 0 && (
          <div className="w-48 flex-shrink-0">
            <TableOfContents sections={report.sections} />
          </div>
        )}

        {/* Center: Report content */}
        <div className="flex-1 min-w-0">
          {isActive ? (
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-6 text-center">
              <p className="text-blue-700 font-medium mb-1">Pipeline running</p>
              <p className="text-sm text-blue-500">
                {report.current_agent
                  ? `${report.current_agent.replace("Agent", "")} agent is working...`
                  : "Starting pipeline..."}
              </p>
            </div>
          ) : report.sections.length === 0 ? (
            <div className="bg-gray-50 border border-gray-200 rounded-xl p-6 text-center text-gray-400 text-sm">
              No sections generated yet.
            </div>
          ) : (
            report.sections.map((section) => (
              <ReportSection key={section.id} section={section} citationMap={citationMap} />
            ))
          )}
        </div>

        {/* Right: Agent status panel */}
        {(isActive || report.sections.length === 0) && id && (
          <AgentStatusPanel reportId={id} />
        )}
      </div>
    </div>
  );
}
