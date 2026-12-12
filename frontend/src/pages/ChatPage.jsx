import React, { useState } from "react";
import { ShieldCheck, BookOpenCheck } from "lucide-react";
import ChatWindow from "../components/ChatWindow";
import { sendChatMessage, extractApiError } from "../services/api";

function formatTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function createWelcomeMessage() {
  return {
    id: "welcome-msg",
    role: "assistant",
    found: true,
    content:
      "Welcome to ShopEasy Customer Support! I can answer questions about ShopEasy's refunds, returns & replacements, delivery & shipping, order cancellations, warranties, and payment policies using only verified company policy documents.\n\nSelect a suggested question above or type your own question below.",
    sources: [],
    timestamp: formatTime(),
  };
}

export default function ChatPage({ health }) {
  const [messages, setMessages] = useState([createWelcomeMessage()]);
  const [inputValue, setInputValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSendMessage = async (rawQuestion) => {
    const question = rawQuestion.trim();
    if (!question || loading) return;

    setError(null);
    setInputValue("");

    const userMsg = {
      id: `user-${Date.now()}`,
      role: "user",
      content: question,
      timestamp: formatTime(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const data = await sendChatMessage(question);
      const botMsg = {
        id: `bot-${Date.now()}`,
        role: "assistant",
        content: data.answer,
        found: data.found,
        sources: data.sources || [],
        conflictDetected: data.conflict_detected,
        responseTimeMs: data.response_time_ms,
        llmMode: data.llm_mode,
        timestamp: formatTime(),
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleClearChat = () => {
    setError(null);
    setMessages([createWelcomeMessage()]);
  };

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      {/* Main Chat Panel */}
      <div className="lg:col-span-9">
        <ChatWindow
          messages={messages}
          inputValue={inputValue}
          onInputChange={setInputValue}
          onSendMessage={handleSendMessage}
          onClearChat={handleClearChat}
          loading={loading}
          error={error}
        />
      </div>

      {/* Right Policy Guardrails Sidebar */}
      <aside className="space-y-4 lg:col-span-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            Grounded RAG Guardrails
          </div>
          <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-600">
            <li>• Answers exclusively from indexed ShopEasy policy documents.</li>
            <li>• Never uses general knowledge or assumptions.</li>
            <li>
              • Returns exactly <code className="rounded bg-slate-100 px-1 py-0.5 font-semibold text-slate-800">Information not found.</code> when unsupported.
            </li>
            <li>• Displays source document, section/page, and cosine retrieval score.</li>
          </ul>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <BookOpenCheck className="h-4 w-4 text-blue-600" />
            Knowledge Base Status
          </div>
          {health ? (
            <dl className="mt-3 space-y-2 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">Policy Documents</dt>
                <dd className="font-semibold text-slate-900">{health.indexed_documents}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">FAISS Chunks</dt>
                <dd className="font-semibold text-slate-900">{health.vector_store_chunks}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">Threshold</dt>
                <dd className="font-semibold text-slate-900">{health.similarity_threshold}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">LLM Mode</dt>
                <dd className="truncate font-semibold text-slate-900" title={health.llm_model}>
                  {health.llm_provider}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="mt-2 text-xs text-slate-500">Connecting to RAG backend...</p>
          )}
        </div>
      </aside>
    </div>
  );
}
