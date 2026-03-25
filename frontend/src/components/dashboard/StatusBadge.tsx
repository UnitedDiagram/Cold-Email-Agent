import type { ReportStatus } from "../../types/report";

const STATUS_STYLES: Record<ReportStatus, string> = {
  PENDING:      "bg-gray-100 text-gray-600",
  IN_PROGRESS:  "bg-blue-100 text-blue-700",
  DRAFT:        "bg-yellow-100 text-yellow-700",
  UNDER_REVIEW: "bg-orange-100 text-orange-700",
  APPROVED:     "bg-green-100 text-green-700",
  REJECTED:     "bg-red-100 text-red-700",
};

const STATUS_LABELS: Record<ReportStatus, string> = {
  PENDING:      "Pending",
  IN_PROGRESS:  "In Progress",
  DRAFT:        "Draft",
  UNDER_REVIEW: "Under Review",
  APPROVED:     "Approved",
  REJECTED:     "Rejected",
};

export function StatusBadge({ status }: { status: ReportStatus }) {
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${STATUS_STYLES[status]}`}>
      {status === "IN_PROGRESS" && (
        <span className="mr-1.5 h-2 w-2 rounded-full bg-blue-500 animate-pulse" />
      )}
      {STATUS_LABELS[status]}
    </span>
  );
}
