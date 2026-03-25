import { useNavigate } from "react-router-dom";
import type { ReportListItem } from "../../types/report";
import { StatusBadge } from "./StatusBadge";

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

export function ReportTable({ reports }: { reports: ReportListItem[] }) {
  const navigate = useNavigate();

  if (reports.length === 0) {
    return (
      <div className="text-center py-16 text-gray-400">
        <p className="text-lg font-medium">No reports yet</p>
        <p className="text-sm mt-1">Create your first research report to get started.</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            {["Ticker", "Company", "Status", "Agent", "Created", ""].map((h) => (
              <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-100">
          {reports.map((r) => (
            <tr
              key={r.id}
              className="hover:bg-gray-50 cursor-pointer transition-colors"
              onClick={() => navigate(`/reports/${r.id}`)}
            >
              <td className="px-4 py-3">
                <span className="font-mono font-semibold text-gray-900">{r.ticker}</span>
              </td>
              <td className="px-4 py-3 text-sm text-gray-700">{r.company_name}</td>
              <td className="px-4 py-3">
                <StatusBadge status={r.status} />
              </td>
              <td className="px-4 py-3 text-xs text-gray-500">
                {r.current_agent ? r.current_agent.replace("Agent", "") : "—"}
              </td>
              <td className="px-4 py-3 text-xs text-gray-500">{fmtDate(r.created_at)}</td>
              <td className="px-4 py-3 text-right">
                <span className="text-xs text-blue-600 hover:text-blue-800">View →</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
