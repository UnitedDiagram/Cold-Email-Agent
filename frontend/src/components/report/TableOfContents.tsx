import type { ReportSection } from "../../types/report";

export function TableOfContents({ sections }: { sections: ReportSection[] }) {
  return (
    <nav className="sticky top-0 bg-white rounded-xl border border-gray-200 p-4">
      <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Contents</p>
      <ul className="space-y-1">
        {sections.map((s) => (
          <li key={s.section_key}>
            <a
              href={`#${s.section_key}`}
              className="text-sm text-gray-600 hover:text-blue-600 block py-0.5 truncate transition-colors"
            >
              {s.title}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
