import { create } from "zustand";
import type { AgentState, PipelineEvent } from "../types/pipeline";
import { AGENT_ORDER } from "../types/pipeline";

interface PipelineState {
  // Map from reportId → agent states
  agentStates: Record<string, Record<string, AgentState>>;
  events: Record<string, PipelineEvent[]>;
  isStreaming: Record<string, boolean>;

  initPipeline: (reportId: string) => void;
  applyEvent: (event: PipelineEvent) => void;
  setStreaming: (reportId: string, streaming: boolean) => void;
  getAgentStates: (reportId: string) => AgentState[];
}

function makeInitialAgentStates(): Record<string, AgentState> {
  return Object.fromEntries(
    AGENT_ORDER.map((name) => [
      name,
      { name, status: "pending", progress_pct: 0, last_message: "", started_at: null, completed_at: null },
    ])
  );
}

export const usePipelineStore = create<PipelineState>((set, get) => ({
  agentStates: {},
  events: {},
  isStreaming: {},

  initPipeline: (reportId) =>
    set((state) => ({
      agentStates: { ...state.agentStates, [reportId]: makeInitialAgentStates() },
      events: { ...state.events, [reportId]: [] },
    })),

  applyEvent: (event) =>
    set((state) => {
      const reportId = event.report_id;
      const agentStates = { ...(state.agentStates[reportId] || makeInitialAgentStates()) };
      const events = [...(state.events[reportId] || [])];

      // Cap at 500 events per report
      if (events.length >= 500) events.shift();
      events.push(event);

      if (event.agent_name && agentStates[event.agent_name]) {
        const agentState = { ...agentStates[event.agent_name] };
        agentState.last_message = event.message;

        switch (event.event_type) {
          case "STARTED":
            agentState.status = "running";
            agentState.started_at = event.occurred_at;
            agentState.progress_pct = 0;
            break;
          case "PROGRESS":
            agentState.status = "running";
            agentState.progress_pct = event.progress_pct ?? agentState.progress_pct;
            break;
          case "COMPLETED":
            agentState.status = "completed";
            agentState.progress_pct = 100;
            agentState.completed_at = event.occurred_at;
            break;
          case "FAILED":
            agentState.status = "failed";
            break;
        }
        agentStates[event.agent_name] = agentState;
      }

      return {
        agentStates: { ...state.agentStates, [reportId]: agentStates },
        events: { ...state.events, [reportId]: events },
      };
    }),

  setStreaming: (reportId, streaming) =>
    set((state) => ({
      isStreaming: { ...state.isStreaming, [reportId]: streaming },
    })),

  getAgentStates: (reportId) => {
    const states = get().agentStates[reportId] || {};
    return AGENT_ORDER.map((name) => states[name] || {
      name,
      status: "pending" as const,
      progress_pct: 0,
      last_message: "",
      started_at: null,
      completed_at: null,
    });
  },
}));
