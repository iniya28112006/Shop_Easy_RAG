import axios from "axios";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "",
  timeout: 60000,
});

export function extractApiError(error) {
  if (error.response?.data?.detail) {
    return typeof error.response.data.detail === "string"
      ? error.response.data.detail
      : JSON.stringify(error.response.data.detail);
  }
  if (error.message) {
    return error.message;
  }
  return "An unexpected network error occurred.";
}

export async function checkHealth() {
  const { data } = await apiClient.get("/api/health");
  return data;
}

export async function sendChatMessage(question, options = {}) {
  const payload = { question };
  if (typeof options.topK === "number") {
    payload.top_k = options.topK;
  }
  if (typeof options.similarityThreshold === "number") {
    payload.similarity_threshold = options.similarityThreshold;
  }
  const { data } = await apiClient.post("/api/chat", payload);
  return data;
}

export async function listDocuments() {
  const { data } = await apiClient.get("/api/documents");
  return data;
}

export async function uploadDocument(file, onProgress) {
  const formData = new FormData();
  formData.append("file", file);

  const { data } = await apiClient.post("/api/documents/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(percent);
      }
    },
  });
  return data;
}

export async function deleteDocument(documentId) {
  const { data } = await apiClient.delete(`/api/documents/${documentId}`);
  return data;
}
