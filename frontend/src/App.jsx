import React, { useEffect, useState } from "react";
import { ShoppingBag, MessageSquare, FolderCog, Activity } from "lucide-react";
import ChatPage from "./pages/ChatPage";
import AdminPage from "./pages/AdminPage";
import { checkHealth } from "./services/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("chat");
  const [health, setHealth] = useState(null);
  const [backendOffline, setBackendOffline] = useState(false);

  const loadHealth = async () => {
    try {
      const data = await checkHealth();
      setHealth(data);
      setBackendOffline(false);
    } catch {
      setBackendOffline(true);
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm">
              <ShoppingBag className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-slate-900 sm:text-lg">
                ShopEasy <span className="font-normal text-slate-500">Customer Support</span>
              </h1>
              <p className="text-xs text-slate-500">
                Policy-Grounded RAG Assistant
              </p>
            </div>
          </div>

          {/* Navigation + Health Badge */}
          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <div
              className={`hidden items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium sm:inline-flex ${
                backendOffline
                  ? "bg-red-50 text-red-700 ring-1 ring-red-200"
                  : health?.status === "healthy"
                  ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
                  : "bg-amber-50 text-amber-700 ring-1 ring-amber-200"
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              {backendOffline
                ? "Backend Offline"
                : health
                ? `RAG Online • ${health.indexed_documents} docs`
                : "Checking RAG..."}
            </div>

            <nav className="flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setActiveTab("chat")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeTab === "chat"
                    ? "bg-white text-blue-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <MessageSquare className="h-3.5 w-3.5" />
                Support Chat
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("admin")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeTab === "admin"
                    ? "bg-white text-blue-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <FolderCog className="h-3.5 w-3.5" />
                Policy Admin
              </button>
            </nav>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-5 sm:px-6">
        {activeTab === "chat" ? (
          <ChatPage health={health} />
        ) : (
          <AdminPage health={health} onKnowledgeBaseChange={loadHealth} />
        )}
      </main>
    </div>
  );
}
