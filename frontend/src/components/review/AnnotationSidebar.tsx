import { useState } from "react";
import { MessageSquare, Flag, CheckCircle2, X } from "lucide-react";
import type { Annotation } from "../../types/annotation";

interface Props {
  annotations: Annotation[];
  onResolve: (id: string) => void;
  onDelete: (id: string) => void;
  onAdd: (content: string, type: "comment" | "flag") => void;
}

const TYPE_ICON = {
  comment: MessageSquare,
  flag: Flag,
  approve_section: CheckCircle2,
};

const TYPE_COLOR = {
  comment: "text-blue-500",
  flag: "text-orange-500",
  approve_section: "text-green-500",
};

export function AnnotationSidebar({ annotations, onResolve, onDelete, onAdd }: Props) {
  const [newContent, setNewContent] = useState("");
  const [newType, setNewType] = useState<"comment" | "flag">("comment");
  const open = annotations.filter((a) => !a.resolved);

  return (
    <div className="w-72 flex-shrink-0">
      <div className="bg-white rounded-xl border border-gray-200 p-4">
        <p className="text-sm font-semibold text-gray-800 mb-3">
          Annotations <span className="text-gray-400 font-normal">({open.length} open)</span>
        </p>

        {/* Add new */}
        <div className="mb-4">
          <div className="flex gap-2 mb-2">
            <button
              onClick={() => setNewType("comment")}
              className={`flex-1 text-xs py-1.5 rounded-md border transition-colors ${
                newType === "comment" ? "bg-blue-50 border-blue-300 text-blue-700" : "border-gray-200 text-gray-500"
              }`}
            >
              Comment
            </button>
            <button
              onClick={() => setNewType("flag")}
              className={`flex-1 text-xs py-1.5 rounded-md border transition-colors ${
                newType === "flag" ? "bg-orange-50 border-orange-300 text-orange-700" : "border-gray-200 text-gray-500"
              }`}
            >
              Flag
            </button>
          </div>
          <textarea
            value={newContent}
            onChange={(e) => setNewContent(e.target.value)}
            placeholder="Add an annotation..."
            className="w-full text-xs border border-gray-200 rounded-md p-2 resize-none focus:outline-none focus:border-blue-400"
            rows={3}
          />
          <button
            onClick={() => { if (newContent.trim()) { onAdd(newContent.trim(), newType); setNewContent(""); } }}
            disabled={!newContent.trim()}
            className="mt-2 w-full text-xs bg-blue-600 text-white py-1.5 rounded-md hover:bg-blue-700 disabled:opacity-40 transition-colors"
          >
            Add
          </button>
        </div>

        {/* List */}
        <div className="space-y-3 max-h-[60vh] overflow-y-auto">
          {open.length === 0 && (
            <p className="text-xs text-gray-400 text-center py-4">No open annotations</p>
          )}
          {open.map((ann) => {
            const Icon = TYPE_ICON[ann.annotation_type] || MessageSquare;
            const color = TYPE_COLOR[ann.annotation_type] || "text-gray-500";
            return (
              <div key={ann.id} className="p-3 rounded-lg bg-gray-50 border border-gray-100">
                <div className="flex items-start gap-2">
                  <Icon size={13} className={`mt-0.5 flex-shrink-0 ${color}`} />
                  <p className="text-xs text-gray-700 flex-1">{ann.content}</p>
                  <div className="flex gap-1 flex-shrink-0">
                    <button
                      onClick={() => onResolve(ann.id)}
                      className="p-0.5 text-gray-400 hover:text-green-600 transition-colors"
                      title="Resolve"
                    >
                      <CheckCircle2 size={13} />
                    </button>
                    <button
                      onClick={() => onDelete(ann.id)}
                      className="p-0.5 text-gray-400 hover:text-red-500 transition-colors"
                      title="Delete"
                    >
                      <X size={13} />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
