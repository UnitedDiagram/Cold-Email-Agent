import { CheckCircle2, XCircle, Loader2, Circle } from "lucide-react";
import type { AgentState } from "../../types/pipeline";
import { AGENT_LABELS, AGENT_DESCRIPTIONS } from "../../types/pipeline";
import clsx from "clsx";

export function AgentStepCard({ agent }: { agent: AgentState }) {
  const label = AGENT_LABELS[agent.name] || agent.name;
  const description = AGENT_DESCRIPTIONS[agent.name] || "";

  return (
    <div className={clsx("p-3 rounded-lg border transition-all", {
      "border-gray-200 bg-white": agent.status === "pending",
      "border-blue-300 bg-blue-50": agent.status === "running",
      "border-green-300 bg-green-50": agent.status === "completed",
      "border-red-300 bg-red-50": agent.status === "failed",
    })}>
      <div className="flex items-start gap-2.5">
        <div className="mt-0.5 flex-shrink-0">
          {agent.status === "pending" && <Circle size={16} className="text-gray-300" />}
          {agent.status === "running" && <Loader2 size={16} className="text-blue-500 animate-spin" />}
          {agent.status === "completed" && <CheckCircle2 size={16} className="text-green-500" />}
          {agent.status === "failed" && <XCircle size={16} className="text-red-500" />}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between">
            <span className={clsx("text-sm font-medium", {
              "text-gray-400": agent.status === "pending",
              "text-blue-700": agent.status === "running",
              "text-green-700": agent.status === "completed",
              "text-red-700": agent.status === "failed",
            })}>
              {label}
            </span>
            {agent.status === "running" && agent.progress_pct > 0 && (
              <span className="text-xs text-blue-500">{agent.progress_pct}%</span>
            )}
          </div>
          <p className="text-xs text-gray-400 mt-0.5 truncate">{description}</p>
          {agent.status === "running" && agent.last_message && (
            <p className="text-xs text-blue-600 mt-1 truncate">{agent.last_message}</p>
          )}
          {agent.status === "running" && (
            <div className="mt-2 h-1 bg-blue-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 transition-all duration-500"
                style={{ width: `${agent.progress_pct}%` }}
              />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
