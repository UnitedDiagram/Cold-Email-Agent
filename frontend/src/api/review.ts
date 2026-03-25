import { apiClient } from "./client";
import type { ReportListItem } from "../types/report";

export const reviewApi = {
  approve: (id: string, notes?: string) =>
    apiClient
      .post<ReportListItem>(`/reports/${id}/approve`, null, { params: notes ? { notes } : {} })
      .then((r) => r.data),

  reject: (id: string, notes?: string) =>
    apiClient
      .post<ReportListItem>(`/reports/${id}/reject`, null, { params: notes ? { notes } : {} })
      .then((r) => r.data),
};
