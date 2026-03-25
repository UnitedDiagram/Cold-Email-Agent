import { useEffect } from "react";
import { reportsApi } from "../api/reports";
import { useReportStore } from "../store/reportStore";

export function useReports() {
  const { reports, loading, setReports, setLoading } = useReportStore();

  const load = async () => {
    setLoading(true);
    try {
      const data = await reportsApi.list();
      setReports(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return { reports, loading, reload: load };
}

export function useReport(id: string | undefined) {
  const { activeReport, setActiveReport, loading, setLoading } = useReportStore();

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    reportsApi.get(id).then((r) => {
      setActiveReport(r);
    }).finally(() => setLoading(false));
  }, [id]);

  return { report: activeReport, loading };
}
