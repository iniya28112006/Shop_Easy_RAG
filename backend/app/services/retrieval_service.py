"""Semantic retrieval, threshold filtering, and cross-document conflict detection."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.schemas import SourceCitation
from app.services.embedding_service import EmbeddingService, embedding_service
from app.services.vector_store import VectorStore, vector_store
from app.utils.config import logger, settings


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    section_or_page: str
    chunk_index: int
    similarity_score: float
    text: str


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk]
    max_similarity_score: float | None
    threshold_used: float
    conflict_detected: bool
    conflict_summary: str | None = None

    def to_citations(self) -> list[SourceCitation]:
        return [
            SourceCitation(
                document_id=c.document_id,
                document_name=c.document_name,
                section_or_page=c.section_or_page,
                chunk_index=c.chunk_index,
                similarity_score=round(c.similarity_score, 4),
                excerpt=c.text[:360] + ("..." if len(c.text) > 360 else ""),
            )
            for c in self.chunks
        ]


_DURATION_PATTERN = re.compile(
    r"\b(\d+)\s*(day|days|business\s+days|working\s+days|hour|hours|month|months|year|years)\b",
    re.IGNORECASE,
)


def _normalize_duration_unit(unit: str) -> str:
    u = re.sub(r"\s+", " ", unit.lower().strip())
    if "day" in u:
        return "days"
    if "hour" in u:
        return "hours"
    if "month" in u:
        return "months"
    if "year" in u:
        return "years"
    return u


def _extract_topic_tokens(text: str) -> set[str]:
    stop = {
        "the", "and", "for", "with", "from", "that", "this", "are", "was", "were",
        "will", "shall", "within", "after", "before", "only", "under", "policy",
        "shopeasy", "customer", "customers", "order", "orders", "product", "products",
        "must", "can", "not", "all", "any", "into", "their", "your", "have", "has",
    }
    words = set(re.findall(r"[a-z]{4,}", text.lower()))
    return words - stop


def detect_policy_conflicts(query: str, chunks: list[RetrievedChunk]) -> tuple[bool, str | None]:
    """Detect conflicting numeric rules/timelines across different source documents."""
    if len(chunks) < 2:
        return False, None

    # Group chunks by document_name
    by_doc: dict[str, list[RetrievedChunk]] = {}
    for ch in chunks:
        by_doc.setdefault(ch.document_name, []).append(ch)

    if len(by_doc) < 2:
        return False, None

    query_tokens = _extract_topic_tokens(query)
    top_score = max(ch.similarity_score for ch in chunks)
    min_conflict_score = max(0.50, settings.similarity_threshold, top_score - 0.12)

    # Check if two different documents both strongly match the query topic yet state
    # conflicting durations for the same unit on overlapping policy lines.
    doc_durations: dict[str, list[tuple[str, str, str]]] = {}
    for doc_name, doc_chunks in by_doc.items():
        for ch in doc_chunks:
            if ch.similarity_score < min_conflict_score:
                continue
            for line in ch.text.split("\n"):
                line_tokens = _extract_topic_tokens(line)
                if query_tokens and not (query_tokens & line_tokens):
                    continue
                for num, unit in _DURATION_PATTERN.findall(line):
                    norm_unit = _normalize_duration_unit(unit)
                    doc_durations.setdefault(doc_name, []).append((num, norm_unit, line.strip()))

    doc_names = list(doc_durations.keys())
    for i in range(len(doc_names)):
        for j in range(i + 1, len(doc_names)):
            d1, d2 = doc_names[i], doc_names[j]
            for num1, unit1, line1 in doc_durations[d1]:
                for num2, unit2, line2 in doc_durations[d2]:
                    if unit1 == unit2 and num1 != num2:
                        overlap = _extract_topic_tokens(line1) & _extract_topic_tokens(line2)
                        if len(overlap) >= 2 and (not query_tokens or (overlap & query_tokens)):
                            summary = (
                                f"Conflicting rules found between '{d1}' ({line1}) "
                                f"and '{d2}' ({line2})."
                            )
                            return True, summary

    return False, None


class RetrievalService:
    """Retrieves relevant policy chunks from FAISS with threshold filtering."""

    def __init__(
        self,
        embedder: EmbeddingService | None = None,
        store: VectorStore | None = None,
    ) -> None:
        self.embedder = embedder or embedding_service
        self.store = store or vector_store

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
    ) -> RetrievalResult:
        k = top_k or settings.top_k
        threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.similarity_threshold
        )

        if self.store.total_chunks() == 0:
            return RetrievalResult(
                chunks=[],
                max_similarity_score=None,
                threshold_used=threshold,
                conflict_detected=False,
            )

        query_vec = self.embedder.embed_query(query)
        raw_results = self.store.search(query_vec, top_k=k)

        if not raw_results:
            return RetrievalResult(
                chunks=[],
                max_similarity_score=None,
                threshold_used=threshold,
                conflict_detected=False,
            )

        max_score = max(score for _, score in raw_results)
        accepted: list[RetrievedChunk] = []

        for chunk_meta, score in raw_results:
            if score >= threshold:
                accepted.append(
                    RetrievedChunk(
                        chunk_id=chunk_meta["chunk_id"],
                        document_id=chunk_meta["document_id"],
                        document_name=chunk_meta["document_name"],
                        section_or_page=chunk_meta["section_or_page"],
                        chunk_index=int(chunk_meta["chunk_index"]),
                        similarity_score=float(score),
                        text=chunk_meta["text"],
                    )
                )

        conflict_detected, conflict_summary = detect_policy_conflicts(query, accepted)

        logger.info(
            "Retrieval query='%s' | candidates=%d | accepted=%d (threshold=%.2f, max=%.4f, conflict=%s)",
            query[:80],
            len(raw_results),
            len(accepted),
            threshold,
            max_score,
            conflict_detected,
        )

        return RetrievalResult(
            chunks=accepted,
            max_similarity_score=round(max_score, 4),
            threshold_used=threshold,
            conflict_detected=conflict_detected,
            conflict_summary=conflict_summary,
        )


retrieval_service = RetrievalService()
