import { apiClient } from "./client";
import type { Report, ReportListItem } from "../types/report";

export const reportsApi = {
  list: (skip = 0, limit = 50) =>
    apiClient.get<ReportListItem[]>("/reports", { params: { skip, limit } }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Report>(`/reports/${id}`).then((r) => r.data),

  create: (ticker: string, company_name: string) =>
    apiClient.post<ReportListItem>("/reports", { ticker, company_name }).then((r) => r.data),

  run: (id: string) =>
    apiClient.post(`/reports/${id}/run`).then((r) => r.data),
};
