import { apiClient } from "./client";
import type { Annotation, CreateAnnotation } from "../types/annotation";

export const annotationsApi = {
  list: (reportId: string) =>
    apiClient.get<Annotation[]>(`/reports/${reportId}/annotations`).then((r) => r.data),

  create: (reportId: string, data: CreateAnnotation) =>
    apiClient.post<Annotation>(`/reports/${reportId}/annotations`, data).then((r) => r.data),

  update: (reportId: string, annId: string, data: Partial<{ content: string; resolved: boolean }>) =>
    apiClient.patch<Annotation>(`/reports/${reportId}/annotations/${annId}`, data).then((r) => r.data),

  delete: (reportId: string, annId: string) =>
    apiClient.delete(`/reports/${reportId}/annotations/${annId}`),
};
