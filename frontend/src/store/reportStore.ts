import { create } from "zustand";
import type { ReportListItem, Report } from "../types/report";

interface ReportState {
  reports: ReportListItem[];
  activeReport: Report | null;
  loading: boolean;
  setReports: (reports: ReportListItem[]) => void;
  setActiveReport: (report: Report | null) => void;
  updateReportStatus: (id: string, status: string, currentAgent?: string | null) => void;
  setLoading: (loading: boolean) => void;
}

export const useReportStore = create<ReportState>((set) => ({
  reports: [],
  activeReport: null,
  loading: false,
  setReports: (reports) => set({ reports }),
  setActiveReport: (activeReport) => set({ activeReport }),
  updateReportStatus: (id, status, currentAgent) =>
    set((state) => ({
      reports: state.reports.map((r) =>
        r.id === id
          ? { ...r, status: status as ReportListItem["status"], current_agent: currentAgent ?? r.current_agent }
          : r
      ),
      activeReport:
        state.activeReport?.id === id
          ? { ...state.activeReport, status: status as Report["status"], current_agent: currentAgent ?? state.activeReport.current_agent }
          : state.activeReport,
    })),
  setLoading: (loading) => set({ loading }),
}));
