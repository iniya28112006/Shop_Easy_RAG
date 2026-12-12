import React, { useRef, useState } from "react";
import { UploadCloud, FileCheck2, AlertCircle, Loader2 } from "lucide-react";
import { uploadDocument, extractApiError } from "../services/api";

const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

export default function DocumentUpload({ onUploaded }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [statusMessage, setStatusMessage] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);

  const validateClientFile = (file) => {
    const lowerName = file.name.toLowerCase();
    const validExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
    if (!validExt) {
      return "Unsupported file type. Please upload a PDF, DOCX, or TXT file.";
    }
    if (file.size === 0) {
      return "Selected file is empty (0 bytes).";
    }
    if (file.size > MAX_SIZE_BYTES) {
      return "File exceeds the 10 MB maximum upload limit.";
    }
    return null;
  };

  const handleFile = async (file) => {
    if (!file) return;
    setErrorMessage(null);
    setStatusMessage(null);

    const validationError = validateClientFile(file);
    if (validationError) {
      setErrorMessage(validationError);
      return;
    }

    setUploading(true);
    setProgress(0);
    try {
      const response = await uploadDocument(file, setProgress);
      setStatusMessage(response.message);
      if (onUploaded) {
        await onUploaded(response.document);
      }
    } catch (err) {
      setErrorMessage(extractApiError(err));
    } finally {
      setUploading(false);
      setProgress(0);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-3">
        <h3 className="text-base font-semibold text-slate-900">Upload Policy Document</h3>
        <p className="text-xs text-slate-500">
          Supported formats: PDF, DOCX, TXT (max 10 MB). Documents are automatically extracted,
          chunked, embedded with all-MiniLM-L6-v2, and stored in FAISS.
        </p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          const droppedFile = e.dataTransfer.files?.[0];
          handleFile(droppedFile);
        }}
        onClick={() => !uploading && inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition ${
          dragging
            ? "border-blue-500 bg-blue-50"
            : "border-slate-300 bg-slate-50/70 hover:border-blue-400 hover:bg-blue-50/40"
        } ${uploading ? "pointer-events-none opacity-70" : ""}`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />

        {uploading ? (
          <div className="flex flex-col items-center gap-2">
            <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
            <p className="text-sm font-medium text-slate-800">
              Extracting text, generating embeddings & updating FAISS... ({progress}%)
            </p>
          </div>
        ) : (
          <>
            <UploadCloud className="mb-2 h-9 w-9 text-blue-600" />
            <p className="text-sm font-medium text-slate-800">
              Click to select a file or drag and drop here
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Duplicate filenames and identical document contents are automatically rejected
            </p>
          </>
        )}
      </div>

      {statusMessage && (
        <div className="mt-3 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-800">
          <FileCheck2 className="h-4 w-4 shrink-0 text-emerald-600" />
          <span>{statusMessage}</span>
        </div>
      )}

      {errorMessage && (
        <div className="mt-3 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0 text-red-600" />
          <span>{errorMessage}</span>
        </div>
      )}
    </div>
  );
}
