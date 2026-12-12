"""Persistent FAISS vector store with synchronized document and chunk metadata."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from app.models.schemas import DocumentInfo
from app.services.document_processor import TextChunk
from app.utils.config import logger, settings


class DuplicateDocumentError(ValueError):
    """Raised when attempting to ingest a duplicate document (same filename or hash)."""


class VectorStore:
    """FAISS IndexFlatIP store backed by atomic disk persistence."""

    def __init__(self, index_dir: Path | None = None, dimension: int = 384) -> None:
        self.index_dir = Path(index_dir or settings.faiss_index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.index_dir / "index.faiss"
        self.metadata_path = self.index_dir / "metadata.json"
        self.dimension = dimension
        self._lock = threading.RLock()

        self._index: faiss.IndexFlatIP = faiss.IndexFlatIP(self.dimension)
        self._documents: dict[str, dict[str, Any]] = {}
        self._chunks: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        with self._lock:
            if self.index_path.exists() and self.metadata_path.exists():
                try:
                    loaded_index = faiss.read_index(str(self.index_path))
                    with open(self.metadata_path, "r", encoding="utf-8") as f:
                        payload = json.load(f)

                    docs = payload.get("documents", {})
                    chunks = payload.get("chunks", [])
                    dim = int(payload.get("dimension", loaded_index.d))

                    if loaded_index.ntotal != len(chunks):
                        logger.warning(
                            "FAISS index count (%d) != metadata chunks (%d); resetting store.",
                            loaded_index.ntotal,
                            len(chunks),
                        )
                        self._reset_in_memory(dim)
                        return

                    self.dimension = dim
                    self._index = loaded_index
                    self._documents = docs
                    self._chunks = chunks
                    logger.info(
                        "Loaded FAISS vector store: %d documents, %d chunks.",
                        len(self._documents),
                        len(self._chunks),
                    )
                    return
                except Exception as exc:
                    logger.error("Failed to load persisted FAISS store (%s); starting fresh.", exc)

            self._reset_in_memory(self.dimension)

    def _reset_in_memory(self, dimension: int) -> None:
        self.dimension = dimension
        self._index = faiss.IndexFlatIP(self.dimension)
        self._documents = {}
        self._chunks = []

    def _persist(self) -> None:
        """Atomically write FAISS index and metadata JSON to disk."""
        tmp_index = self.index_dir / "index.faiss.tmp"
        tmp_meta = self.index_dir / "metadata.json.tmp"

        faiss.write_index(self._index, str(tmp_index))
        payload = {
            "dimension": self.dimension,
            "documents": self._documents,
            "chunks": self._chunks,
        }
        with open(tmp_meta, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        os.replace(tmp_index, self.index_path)
        os.replace(tmp_meta, self.metadata_path)

    def check_duplicate(self, filename: str, file_hash: str) -> str | None:
        """Return conflicting reason if duplicate exists, else None."""
        normalized_name = filename.strip().lower()
        with self._lock:
            for doc in self._documents.values():
                if doc["file_hash"] == file_hash:
                    return (
                        f"Identical document content already uploaded as '{doc['filename']}'."
                    )
                if doc["filename"].strip().lower() == normalized_name:
                    return (
                        f"A document named '{doc['filename']}' already exists. "
                        "Delete the existing document before uploading a replacement."
                    )
        return None

    def add_document(
        self,
        document_info: DocumentInfo,
        chunks: list[TextChunk],
        embeddings: np.ndarray,
    ) -> DocumentInfo:
        """Add document metadata, chunks, and embeddings to FAISS and persist."""
        if not chunks:
            raise ValueError("Cannot index a document with 0 chunks.")
        if embeddings.shape[0] != len(chunks):
            raise ValueError("Mismatch between chunk count and embedding count.")

        vectors = np.ascontiguousarray(embeddings, dtype=np.float32)

        with self._lock:
            dup_msg = self.check_duplicate(document_info.filename, document_info.file_hash)
            if dup_msg:
                raise DuplicateDocumentError(dup_msg)

            if self._index.ntotal == 0 and vectors.shape[1] != self.dimension:
                self.dimension = int(vectors.shape[1])
                self._index = faiss.IndexFlatIP(self.dimension)

            if vectors.shape[1] != self.dimension:
                raise ValueError(
                    f"Embedding dimension {vectors.shape[1]} does not match index dimension {self.dimension}."
                )

            self._index.add(vectors)
            for chunk in chunks:
                self._chunks.append(
                    {
                        "chunk_id": chunk.chunk_id,
                        "document_id": chunk.document_id,
                        "document_name": chunk.document_name,
                        "file_type": chunk.file_type,
                        "chunk_index": chunk.chunk_index,
                        "section_or_page": chunk.section_or_page,
                        "text": chunk.text,
                    }
                )

            self._documents[document_info.document_id] = document_info.model_dump()
            self._persist()
            logger.info(
                "Indexed document '%s' (%s) with %d chunks.",
                document_info.filename,
                document_info.document_id,
                len(chunks),
            )
            return document_info

    def delete_document(self, document_id: str) -> tuple[str, int] | None:
        """Delete document and rebuild FAISS index without its vectors. Returns (filename, deleted_chunks)."""
        with self._lock:
            doc = self._documents.get(document_id)
            if not doc:
                return None

            filename = doc["filename"]
            kept_indices: list[int] = []
            kept_chunks: list[dict[str, Any]] = []
            deleted_count = 0

            for idx, chunk in enumerate(self._chunks):
                if chunk["document_id"] == document_id:
                    deleted_count += 1
                else:
                    kept_indices.append(idx)
                    kept_chunks.append(chunk)

            new_index = faiss.IndexFlatIP(self.dimension)
            if kept_indices:
                kept_vectors = np.vstack(
                    [self._index.reconstruct(i) for i in kept_indices]
                ).astype(np.float32)
                new_index.add(np.ascontiguousarray(kept_vectors))

            self._index = new_index
            self._chunks = kept_chunks
            del self._documents[document_id]
            self._persist()
            logger.info(
                "Deleted document '%s' (%s); removed %d chunks from FAISS.",
                filename,
                document_id,
                deleted_count,
            )
            return filename, deleted_count

    def list_documents(self) -> list[DocumentInfo]:
        with self._lock:
            docs = [DocumentInfo(**doc) for doc in self._documents.values()]
            docs.sort(key=lambda d: d.uploaded_at, reverse=True)
            return docs

    def get_document(self, document_id: str) -> DocumentInfo | None:
        with self._lock:
            raw = self._documents.get(document_id)
            return DocumentInfo(**raw) if raw else None

    def total_chunks(self) -> int:
        with self._lock:
            return len(self._chunks)

    def total_documents(self) -> int:
        with self._lock:
            return len(self._documents)

    def search(self, query_embedding: np.ndarray, top_k: int) -> list[tuple[dict[str, Any], float]]:
        """Search FAISS for top_k chunks and return (chunk_metadata, cosine_similarity)."""
        with self._lock:
            if self._index.ntotal == 0 or not self._chunks:
                return []

            k = min(max(1, top_k), self._index.ntotal)
            query_vec = np.ascontiguousarray(query_embedding, dtype=np.float32)
            if query_vec.ndim == 1:
                query_vec = query_vec.reshape(1, -1)

            scores, indices = self._index.search(query_vec, k)
            results: list[tuple[dict[str, Any], float]] = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self._chunks):
                    continue
                results.append((self._chunks[idx], float(score)))
            return results


vector_store = VectorStore()
