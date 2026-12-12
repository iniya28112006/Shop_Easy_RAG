import React from "react";
import { Bot, User, AlertTriangle, ShieldAlert, Clock } from "lucide-react";
import SourceCard from "./SourceCard";

export default function MessageBubble({ message }) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end gap-3">
        <div className="max-w-2xl rounded-2xl rounded-tr-sm bg-blue-600 px-4 py-3 text-sm leading-relaxed text-white shadow-sm">
          <p className="whitespace-pre-wrap">{message.content}</p>
          {message.timestamp && (
            <p className="mt-1 text-right text-[10px] text-blue-100">{message.timestamp}</p>
          )}
        </div>
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-blue-100 text-blue-700">
          <User className="h-4 w-4" />
        </div>
      </div>
    );
  }

  const isNotFound = message.found === false || message.content.trim() === "Information not found.";

  return (
    <div className="flex items-start gap-3">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-800 text-white">
        <Bot className="h-4 w-4" />
      </div>

      <div className="w-full max-w-3xl space-y-2.5">
        <div
          className={`rounded-2xl rounded-tl-sm border px-4 py-3 text-sm leading-relaxed shadow-sm ${
            isNotFound
              ? "border-amber-200 bg-amber-50/70 text-slate-800"
              : "border-slate-200 bg-white text-slate-800"
          }`}
        >
          {message.conflictDetected && (
            <div className="mb-2.5 flex items-center gap-2 rounded-lg border border-orange-200 bg-orange-50 px-3 py-2 text-xs text-orange-800">
              <ShieldAlert className="h-4 w-4 shrink-0 text-orange-600" />
              <span>
                Potentially conflicting policy rules were detected across multiple documents. Both
                perspectives are shown without guessing.
              </span>
            </div>
          )}

          {isNotFound && (
            <div className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold text-amber-800">
              <AlertTriangle className="h-3.5 w-3.5" />
              No matching policy information found
            </div>
          )}

          <p className="whitespace-pre-wrap">{message.content}</p>

          <div className="mt-2.5 flex flex-wrap items-center gap-3 border-t border-slate-100 pt-2 text-[11px] text-slate-500">
            {message.timestamp && <span>{message.timestamp}</span>}
            {typeof message.responseTimeMs === "number" && (
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3 w-3" /> {message.responseTimeMs} ms
              </span>
            )}
            {message.llmMode && <span>Mode: {message.llmMode}</span>}
          </div>
        </div>

        {message.sources && message.sources.length > 0 && (
          <div className="space-y-2 pl-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Retrieved Policy Citations ({message.sources.length})
            </p>
            {message.sources.map((source, idx) => (
              <SourceCard
                key={`${source.document_id}-${source.chunk_index}-${idx}`}
                source={source}
                index={idx}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
