import React, { useEffect, useState } from "react";
import {
  FileText,
  Trash2,
  RefreshCw,
  Database,
  Layers,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";
import DocumentUpload from "../components/DocumentUpload";
import { listDocuments, deleteDocument, extractApiError } from "../services/api";

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function AdminPage({ health, onKnowledgeBaseChange }) {
  const [documents, setDocuments] = useState([]);
  const [totalChunks, setTotalChunks] = useState(0);
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const [feedback, setFeedback] = useState(null);
  const [error, setError] = useState(null);

  const fetchDocuments = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listDocuments();
      setDocuments(data.documents || []);
      setTotalChunks(data.total_chunks || 0);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleUploaded = async () => {
    await fetchDocuments();
    if (onKnowledgeBaseChange) {
      await onKnowledgeBaseChange();
    }
  };

  const handleDelete = async (doc) => {
    setDeletingId(doc.document_id);
    setError(null);
    setFeedback(null);
    try {
      const res = await deleteDocument(doc.document_id);
      setFeedback(res.message);
      await fetchDocuments();
      if (onKnowledgeBaseChange) {
        await onKnowledgeBaseChange();
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Metrics Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="rounded-xl bg-blue-50 p-2.5 text-blue-600">
            <FileText className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs text-slate-500">Indexed Policy Documents</p>
            <p className="text-xl font-bold text-slate-900">{documents.length}</p>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-600">
            <Layers className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs text-slate-500">FAISS Vector Chunks</p>
            <p className="text-xl font-bold text-slate-900">{totalChunks}</p>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="rounded-xl bg-emerald-50 p-2.5 text-emerald-600">
            <Database className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs text-slate-500">Embedding Model</p>
            <p className="truncate text-sm font-semibold text-slate-900">
              {health?.embedding_model || "sentence-transformers/all-MiniLM-L6-v2"}
            </p>
          </div>
        </div>
      </div>

      {/* Upload Section */}
      <DocumentUpload onUploaded={handleUploaded} />

      {/* Documents List */}
      <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">
              Uploaded Policy Knowledge Base
            </h3>
            <p className="text-xs text-slate-500">
              Deleting a document immediately removes its chunks from FAISS so they are no longer
              retrievable.
            </p>
          </div>

          <button
            type="button"
            onClick={fetchDocuments}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>

        {feedback && (
          <div className="mx-5 mt-4 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
            <span>{feedback}</span>
          </div>
        )}

        {error && (
          <div className="mx-5 mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
            <AlertCircle className="h-4 w-4 shrink-0 text-red-600" />
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
            <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
            Loading indexed documents...
          </div>
        ) : documents.length === 0 ? (
          <div className="py-12 text-center text-sm text-slate-500">
            No policy documents indexed yet. Upload a PDF, DOCX, or TXT file above.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {documents.map((doc) => (
              <div
                key={doc.document_id}
                className="flex flex-col justify-between gap-3 px-5 py-4 sm:flex-row sm:items-center"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="truncate text-sm font-semibold text-slate-900">
                      {doc.filename}
                    </span>
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-slate-700">
                      {doc.file_type}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                      <CheckCircle2 className="h-3 w-3" />
                      {doc.status}
                    </span>
                    {doc.is_sample && (
                      <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[11px] font-medium text-blue-700">
                        Demonstration Policy
                      </span>
                    )}
                  </div>

                  <p className="text-xs text-slate-500">
                    {doc.chunk_count} chunks • {formatBytes(doc.file_size_bytes)} • Indexed{" "}
                    {new Date(doc.uploaded_at).toLocaleString()}
                  </p>

                  {doc.sections_or_pages && doc.sections_or_pages.length > 0 && (
                    <p className="truncate text-[11px] text-slate-500">
                      Sections/Pages: {doc.sections_or_pages.slice(0, 4).join(" • ")}
                      {doc.sections_or_pages.length > 4
                        ? ` (+${doc.sections_or_pages.length - 4} more)`
                        : ""}
                    </p>
                  )}
                </div>

                <button
                  type="button"
                  disabled={deletingId === doc.document_id}
                  onClick={() => handleDelete(doc)}
                  className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-100 disabled:opacity-50"
                >
                  {deletingId === doc.document_id ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Removing...
                    </>
                  ) : (
                    <>
                      <Trash2 className="h-3.5 w-3.5" />
                      Remove
                    </>
                  )}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
