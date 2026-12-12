"""Pydantic models for API requests and responses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    file_hash: str
    chunk_count: int
    status: Literal["indexed", "processing", "error"] = "indexed"
    uploaded_at: str
    is_sample: bool = False
    sections_or_pages: list[str] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    message: str
    document: DocumentInfo


class DocumentListResponse(BaseModel):
    documents: list[DocumentInfo]
    total_documents: int
    total_chunks: int


class DocumentDeleteResponse(BaseModel):
    message: str
    document_id: str
    filename: str
    deleted_chunks: int


class SourceCitation(BaseModel):
    document_id: str
    document_name: str
    section_or_page: str
    chunk_index: int
    similarity_score: float = Field(
        ...,
        description="Cosine retrieval similarity score between the query and chunk (not factual certainty).",
    )
    score_label: str = "Retrieval Similarity Score (not factual certainty)"
    excerpt: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="Customer support question")
    top_k: int | None = Field(default=None, ge=1, le=20)
    similarity_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class ChatResponse(BaseModel):
    answer: str
    found: bool
    sources: list[SourceCitation] = Field(default_factory=list)
    retrieval_threshold: float
    max_similarity_score: float | None = None
    conflict_detected: bool = False
    response_time_ms: float
    llm_mode: str


class HealthResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    embedding_model: str
    embedding_model_loaded: bool
    vector_store_chunks: int
    indexed_documents: int
    llm_provider: str
    llm_model: str
    llm_configured: bool
    similarity_threshold: float
