import { useEffect, useRef, useCallback } from "react";
import type { PipelineEvent } from "../types/pipeline";
import { usePipelineStore } from "../store/pipelineStore";
import { useReportStore } from "../store/reportStore";

const API_URL = import.meta.env.VITE_API_URL || "";

export function useSSE(reportId: string | null) {
  const esRef = useRef<EventSource | null>(null);
  const retryRef = useRef(0);
  const applyEvent = usePipelineStore((s) => s.applyEvent);
  const setStreaming = usePipelineStore((s) => s.setStreaming);
  const initPipeline = usePipelineStore((s) => s.initPipeline);
  const updateReportStatus = useReportStore((s) => s.updateReportStatus);

  const connect = useCallback(() => {
    if (!reportId) return;

    const token = localStorage.getItem("access_token");
    if (!token) return;

    // EventSource doesn't support headers directly — use query param for auth
    const url = `${API_URL}/api/v1/reports/${reportId}/stream?token=${token}`;

    if (esRef.current) {
      esRef.current.close();
    }

    initPipeline(reportId);
    setStreaming(reportId, true);

    const es = new EventSource(url);
    esRef.current = es;

    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);

        if (data.type === "keepalive") return;

        if (data.type === "done" || data.event_type === "PIPELINE_COMPLETE") {
          setStreaming(reportId, false);
          es.close();
          updateReportStatus(reportId, "UNDER_REVIEW", null);
          return;
        }

        if (data.event_type === "PIPELINE_FAILED") {
          setStreaming(reportId, false);
          es.close();
          updateReportStatus(reportId, "PENDING", null);
          return;
        }

        const event = data as PipelineEvent;
        applyEvent(event);

        // Update report status in store
        if (event.event_type === "STARTED" && event.agent_name) {
          updateReportStatus(reportId, "IN_PROGRESS", event.agent_name);
        }
      } catch {
        // ignore parse errors
      }
    };

    es.onerror = () => {
      es.close();
      setStreaming(reportId, false);
      // Exponential backoff: 1s, 2s, 4s, 8s, cap at 30s
      const delay = Math.min(1000 * Math.pow(2, retryRef.current), 30000);
      retryRef.current = Math.min(retryRef.current + 1, 5);
      setTimeout(connect, delay);
    };

    es.addEventListener("open", () => {
      retryRef.current = 0; // reset backoff on success
    });
  }, [reportId, applyEvent, setStreaming, initPipeline, updateReportStatus]);

  useEffect(() => {
    if (!reportId) return;
    connect();
    return () => {
      esRef.current?.close();
      if (reportId) setStreaming(reportId, false);
    };
  }, [reportId, connect]);
}
