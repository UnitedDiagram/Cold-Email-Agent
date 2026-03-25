import * as Popover from "@radix-ui/react-popover";
import { ExternalLink, BookOpen } from "lucide-react";
import type { Citation } from "../../types/report";

interface Props {
  citationKey: string;
  citationMap: Map<string, Citation>;
}

export function CitationTooltip({ citationKey, citationMap }: Props) {
  const citation = citationMap.get(citationKey);

  const sourceColor = {
    SEC_EDGAR: "bg-blue-50 text-blue-700 border-blue-200",
    YFINANCE: "bg-green-50 text-green-700 border-green-200",
    RAG_MEMORY: "bg-purple-50 text-purple-700 border-purple-200",
  }[citation?.source || "SEC_EDGAR"] || "bg-gray-50 text-gray-700 border-gray-200";

  return (
    <Popover.Root>
      <Popover.Trigger asChild>
        <sup className="cursor-pointer text-blue-500 hover:text-blue-700 ml-0.5 text-[10px] font-bold">
          [{citationKey.slice(0, 8)}]
        </sup>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          className="z-50 w-80 bg-white rounded-xl shadow-xl border border-gray-200 p-4 text-sm"
          sideOffset={8}
        >
          {citation ? (
            <>
              <div className="flex items-center gap-2 mb-3">
                <BookOpen size={14} className="text-gray-500" />
                <span className={`text-xs font-medium px-2 py-0.5 rounded-full border ${sourceColor}`}>
                  {citation.source.replace("_", " ")}
                </span>
                {citation.filing_type && (
                  <span className="text-xs text-gray-500">{citation.filing_type}</span>
                )}
                {citation.filing_date && (
                  <span className="text-xs text-gray-400">{citation.filing_date}</span>
                )}
              </div>
              {citation.section_ref && (
                <p className="text-xs text-gray-500 mb-2 font-medium">{citation.section_ref}</p>
              )}
              <p className="text-xs text-gray-600 italic bg-gray-50 p-2 rounded border border-gray-100 mb-2 line-clamp-4">
                "{citation.excerpt}"
              </p>
              <p className="text-xs text-gray-700">{citation.claim_summary}</p>
              {citation.url && (
                <a
                  href={citation.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-3 flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800"
                >
                  <ExternalLink size={12} />
                  View source
                </a>
              )}
            </>
          ) : (
            <p className="text-xs text-gray-400">Citation not found: {citationKey}</p>
          )}
          <Popover.Arrow className="fill-white stroke-gray-200 stroke-1" />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
