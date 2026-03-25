import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ReportSection as ReportSectionType, Citation } from "../../types/report";
import { CitationTooltip } from "./CitationTooltip";

interface Props {
  section: ReportSectionType;
  citationMap: Map<string, Citation>;
}

// Custom markdown components that intercept footnote references [^key]
function buildComponents(citationMap: Map<string, Citation>) {
  return {
    // Override text rendering to parse [^key] patterns
    p: ({ children, ...props }: React.HTMLAttributes<HTMLParagraphElement> & { children?: React.ReactNode }) => {
      const processChildren = (children: React.ReactNode): React.ReactNode => {
        if (typeof children === "string") {
          const parts = children.split(/(\[\^[^\]]+\])/);
          if (parts.length === 1) return children;
          return parts.map((part, i) => {
            const match = part.match(/^\[\^([^\]]+)\]$/);
            if (match) {
              return <CitationTooltip key={i} citationKey={match[1]} citationMap={citationMap} />;
            }
            return part;
          });
        }
        if (Array.isArray(children)) {
          return children.map((child, i) =>
            typeof child === "string" ? (
              <span key={i}>{processChildren(child)}</span>
            ) : (
              child
            )
          );
        }
        return children;
      };

      return <p {...props}>{processChildren(children)}</p>;
    },
  };
}

export function ReportSection({ section, citationMap }: Props) {
  const components = buildComponents(citationMap);

  return (
    <div id={section.section_key} className="mb-10 scroll-mt-6">
      <div className="flex items-baseline justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-900">{section.title}</h2>
        <div className="flex items-center gap-3 text-xs text-gray-400">
          <span>{section.word_count.toLocaleString()} words</span>
          <span className="bg-gray-100 px-2 py-0.5 rounded text-gray-500">{section.agent_source.replace("Agent", "")}</span>
          {section.citations.length > 0 && (
            <span>{section.citations.length} citations</span>
          )}
        </div>
      </div>
      <div className="prose prose-gray max-w-none prose-sm prose-headings:font-semibold prose-a:text-blue-600 prose-code:text-sm">
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={components as React.ComponentProps<typeof ReactMarkdown>["components"]}>
          {section.content}
        </ReactMarkdown>
      </div>
    </div>
  );
}
