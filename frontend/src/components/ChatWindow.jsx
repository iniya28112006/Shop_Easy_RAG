import React, { useEffect, useRef } from "react";
import { Sparkles, Trash2, AlertCircle, Loader2, Bot } from "lucide-react";
import MessageBubble from "./MessageBubble";
import ChatInput from "./ChatInput";

export const SUGGESTED_QUESTIONS = [
  "What is the refund policy?",
  "Can I return a damaged product?",
  "How can I cancel my order?",
  "How long does delivery take?",
  "What is the warranty period?",
  "What should I do if my payment fails?",
];

export default function ChatWindow({
  messages,
  inputValue,
  onInputChange,
  onSendMessage,
  onClearChat,
  loading,
  error,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  return (
    <div className="flex h-[calc(100vh-11.5rem)] min-h-[520px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      {/* Chat Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3 sm:px-6">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">
            ShopEasy Policy Support Assistant
          </h2>
          <p className="text-xs text-slate-500">
            Strictly answers from indexed company documents or responds &ldquo;Information not found.&rdquo;
          </p>
        </div>

        <button
          type="button"
          onClick={onClearChat}
          disabled={loading || messages.length <= 1}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Clear conversation
        </button>
      </div>

      {/* Suggested Questions Bar */}
      <div className="border-b border-slate-100 bg-slate-50/50 px-4 py-2.5 sm:px-6">
        <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          <Sparkles className="h-3.5 w-3.5 text-blue-600" />
          Suggested Customer Questions
        </div>
        <div className="flex flex-wrap gap-1.5">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              disabled={loading}
              onClick={() => onSendMessage(q)}
              className="rounded-full border border-blue-200 bg-blue-50/80 px-3 py-1 text-xs font-medium text-blue-800 transition hover:border-blue-300 hover:bg-blue-100 disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 space-y-5 overflow-y-auto bg-slate-50/30 p-4 sm:p-6">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {loading && (
          <div className="flex items-start gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-800 text-white">
              <Bot className="h-4 w-4" />
            </div>
            <div className="inline-flex items-center gap-2 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-sm">
              <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
              <span>Searching policy documents and verifying grounded answer...</span>
            </div>
          </div>
        )}

        {error && (
          <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input Area */}
      <ChatInput
        value={inputValue}
        onChange={onInputChange}
        onSubmit={() => onSendMessage(inputValue)}
        disabled={loading}
      />
    </div>
  );
}
