import { AgentStepCard } from "./AgentStepCard";
import { usePipelineStore } from "../../store/pipelineStore";
import { Zap } from "lucide-react";

export function AgentStatusPanel({ reportId }: { reportId: string }) {
  const agentStates = usePipelineStore((s) => s.getAgentStates(reportId));
  const isStreaming = usePipelineStore((s) => s.isStreaming[reportId]);
  const completedCount = agentStates.filter((a) => a.status === "completed").length;

  return (
    <div className="w-64 flex-shrink-0">
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <div className="flex items-center gap-2 mb-4">
          <Zap size={16} className={isStreaming ? "text-blue-500" : "text-gray-400"} />
          <span className="text-sm font-semibold text-gray-800">Agent Pipeline</span>
          <span className="ml-auto text-xs text-gray-500">{completedCount}/6</span>
        </div>
        <div className="space-y-2">
          {agentStates.map((agent) => (
            <AgentStepCard key={agent.name} agent={agent} />
          ))}
        </div>
        {!isStreaming && completedCount === 6 && (
          <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-700 text-center font-medium">
            Report ready for review
          </div>
        )}
      </div>
    </div>
  );
}
