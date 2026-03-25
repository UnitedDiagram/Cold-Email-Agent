import { useParams, useNavigate } from "react-router-dom";
import { useState, useMemo } from "react";
import { useReport } from "../hooks/useReport";
import { useAnnotations } from "../hooks/useAnnotations";
import { reviewApi } from "../api/review";
import { ReportSection } from "../components/report/ReportSection";
import { TableOfContents } from "../components/report/TableOfContents";
import { AnnotationSidebar } from "../components/review/AnnotationSidebar";
import { SignOffModal } from "../components/review/SignOffModal";
import { StatusBadge } from "../components/dashboard/StatusBadge";
import type { Citation } from "../types/report";

export function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { report, loading } = useReport(id);
  const { annotations, create, resolve, remove } = useAnnotations(id!);
  const [signOffOpen, setSignOffOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const citationMap = useMemo(() => {
    const map = new Map<string, Citation>();
    report?.sections?.forEach((s) =>
      s.citations?.forEach((c) => map.set(c.citation_key, c))
    );
    return map;
  }, [report?.sections]);

  const handleApprove = async (notes: string) => {
    if (!id) return;
    setSubmitting(true);
    try {
      await reviewApi.approve(id, notes);
      setSignOffOpen(false);
      navigate("/dashboard");
    } finally {
      setSubmitting(false);
    }
  };

  const handleReject = async (notes: string) => {
    if (!id) return;
    setSubmitting(true);
    try {
      await reviewApi.reject(id, notes);
      setSignOffOpen(false);
      navigate("/dashboard");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !report) {
    return <div className="flex items-center justify-center h-64 text-gray-400 text-sm">Loading...</div>;
  }

  if (!report) return null;

  return (
    <div>
      <div className="mb-6 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <h1 className="text-2xl font-bold text-gray-900">{report.company_name}</h1>
            <span className="font-mono font-semibold text-gray-500">{report.ticker}</span>
            <StatusBadge status={report.status} />
          </div>
          <p className="text-sm text-gray-500">
            Analyst review — {annotations.filter((a) => !a.resolved).length} open annotations
          </p>
        </div>
        {report.status === "UNDER_REVIEW" && (
          <button
            onClick={() => setSignOffOpen(true)}
            disabled={submitting}
            className="px-5 py-2.5 bg-green-600 text-white text-sm font-medium rounded-xl hover:bg-green-700 disabled:opacity-50 transition-colors"
          >
            Sign Off →
          </button>
        )}
      </div>

      <div className="flex gap-6">
        {report.sections.length > 0 && (
          <div className="w-44 flex-shrink-0">
            <TableOfContents sections={report.sections} />
          </div>
        )}

        <div className="flex-1 min-w-0">
          {report.sections.map((section) => (
            <ReportSection key={section.id} section={section} citationMap={citationMap} />
          ))}
        </div>

        <AnnotationSidebar
          annotations={annotations}
          onResolve={resolve}
          onDelete={remove}
          onAdd={(content, type) => create({ annotation_type: type, content })}
        />
      </div>

      <SignOffModal
        open={signOffOpen}
        onClose={() => setSignOffOpen(false)}
        onApprove={handleApprove}
        onReject={handleReject}
        ticker={report.ticker}
      />
    </div>
  );
}
