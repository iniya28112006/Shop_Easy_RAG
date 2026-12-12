import React, { useState } from "react";
import { FileText, ChevronDown, ChevronUp, Info } from "lucide-react";

export default function SourceCard({ source, index }) {
  const [expanded, setExpanded] = useState(false);
  const scorePercent = Math.max(0, Math.min(100, Math.round(source.similarity_score * 100)));

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-3 text-xs transition hover:border-blue-300">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-start gap-2">
          <div className="mt-0.5 rounded-md bg-blue-100 p-1.5 text-blue-700">
            <FileText className="h-3.5 w-3.5" />
          </div>
          <div>
            <p className="font-semibold text-slate-800">
              Source {index + 1}: {source.document_name}
            </p>
            <p className="mt-0.5 text-slate-600">
              Section / Page:{" "}
              <span className="font-medium text-slate-800">{source.section_or_page}</span>
            </p>
          </div>
        </div>

        <div className="flex flex-col items-end">
          <span
            className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-0.5 font-medium text-blue-800 ring-1 ring-inset ring-blue-200"
            title="Cosine similarity between your question and this policy chunk. Higher means closer semantic match, not factual certainty."
          >
            <Info className="h-3 w-3 text-blue-600" />
            Retrieval Score: {source.similarity_score.toFixed(3)} ({scorePercent}%)
          </span>
          <span className="mt-1 text-[10px] text-slate-500">
            Retrieval similarity only (not factual certainty)
          </span>
        </div>
      </div>

      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
        <div
          className="h-full rounded-full bg-blue-600 transition-all"
          style={{ width: `${scorePercent}%` }}
        />
      </div>

      <div className="mt-2">
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="inline-flex items-center gap-1 font-medium text-blue-700 hover:text-blue-900"
        >
          {expanded ? (
            <>
              <ChevronUp className="h-3.5 w-3.5" /> Hide policy excerpt
            </>
          ) : (
            <>
              <ChevronDown className="h-3.5 w-3.5" /> View retrieved policy excerpt
            </>
          )}
        </button>

        {expanded && (
          <blockquote className="mt-2 whitespace-pre-wrap rounded-lg border border-slate-200 bg-white p-2.5 text-xs leading-relaxed text-slate-700">
            {source.excerpt}
          </blockquote>
        )}
      </div>
    </div>
  );
}
