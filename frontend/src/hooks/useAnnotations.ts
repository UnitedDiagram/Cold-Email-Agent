import { useState, useEffect, useCallback } from "react";
import { annotationsApi } from "../api/annotations";
import type { Annotation, CreateAnnotation } from "../types/annotation";

export function useAnnotations(reportId: string) {
  const [annotations, setAnnotations] = useState<Annotation[]>([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    if (!reportId) return;
    setLoading(true);
    try {
      const data = await annotationsApi.list(reportId);
      setAnnotations(data);
    } finally {
      setLoading(false);
    }
  }, [reportId]);

  useEffect(() => { load(); }, [load]);

  const create = async (data: CreateAnnotation) => {
    const ann = await annotationsApi.create(reportId, data);
    setAnnotations((prev) => [...prev, ann]);
    return ann;
  };

  const resolve = async (annId: string) => {
    const updated = await annotationsApi.update(reportId, annId, { resolved: true });
    setAnnotations((prev) => prev.map((a) => (a.id === annId ? updated : a)));
  };

  const remove = async (annId: string) => {
    await annotationsApi.delete(reportId, annId);
    setAnnotations((prev) => prev.filter((a) => a.id !== annId));
  };

  return { annotations, loading, create, resolve, remove, reload: load };
}
