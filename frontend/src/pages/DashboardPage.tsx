import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { PlusCircle, RefreshCw } from "lucide-react";
import { ReportTable } from "../components/dashboard/ReportTable";
import { useReports } from "../hooks/useReport";

export function DashboardPage() {
  const { reports, loading, reload } = useReports();
  const navigate = useNavigate();

  // Poll for status updates every 10s if any reports are IN_PROGRESS
  useEffect(() => {
    const hasActive = reports.some((r) => r.status === "IN_PROGRESS");
    if (!hasActive) return;
    const interval = setInterval(reload, 10_000);
    return () => clearInterval(interval);
  }, [reports, reload]);

  const stats = {
    total: reports.length,
    pending: reports.filter((r) => r.status === "PENDING").length,
    inProgress: reports.filter((r) => r.status === "IN_PROGRESS").length,
    underReview: reports.filter((r) => r.status === "UNDER_REVIEW").length,
    approved: reports.filter((r) => r.status === "APPROVED").length,
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Research Dashboard</h1>
          <p className="text-sm text-gray-500 mt-0.5">Manage and track your equity research reports</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={reload}
            className="flex items-center gap-2 px-3 py-2 text-sm text-gray-600 border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors"
          >
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
          <button
            onClick={() => navigate("/reports/new")}
            className="flex items-center gap-2 px-4 py-2 text-sm font-medium bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            <PlusCircle size={14} />
            New Report
          </button>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-5 gap-4 mb-6">
        {[
          { label: "Total", value: stats.total, color: "text-gray-800" },
          { label: "Pending", value: stats.pending, color: "text-gray-500" },
          { label: "In Progress", value: stats.inProgress, color: "text-blue-600" },
          { label: "Under Review", value: stats.underReview, color: "text-orange-600" },
          { label: "Approved", value: stats.approved, color: "text-green-600" },
        ].map(({ label, value, color }) => (
          <div key={label} className="bg-white rounded-xl border border-gray-200 p-4">
            <p className="text-xs text-gray-500 mb-1">{label}</p>
            <p className={`text-2xl font-bold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        {loading && reports.length === 0 ? (
          <div className="text-center py-16 text-gray-400 text-sm">Loading reports...</div>
        ) : (
          <ReportTable reports={reports} />
        )}
      </div>
    </div>
  );
}
