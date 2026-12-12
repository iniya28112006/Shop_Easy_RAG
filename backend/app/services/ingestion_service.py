"""Shared document ingestion pipeline for API uploads and sample policy loading."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.models.schemas import DocumentInfo
from app.services.document_processor import (
    chunk_segments,
    compute_sha256,
    extract_segments,
    validate_file_metadata,
)
from app.services.embedding_service import EmbeddingService, embedding_service
from app.services.vector_store import DuplicateDocumentError, VectorStore, vector_store
from app.utils.config import logger, settings


def ingest_document_bytes(
    filename: str,
    content: bytes,
    *,
    is_sample: bool = False,
    store: VectorStore | None = None,
    embedder: EmbeddingService | None = None,
) -> DocumentInfo:
    """Validate, extract, chunk, embed, and index a document into FAISS."""
    target_store = store or vector_store
    target_embedder = embedder or embedding_service

    # Validate extension, non-empty, max size before hashing/extracting
    validate_file_metadata(filename, content)
    file_hash = compute_sha256(content)

    dup_msg = target_store.check_duplicate(filename, file_hash)
    if dup_msg:
        raise DuplicateDocumentError(dup_msg)

    ext, segments = extract_segments(filename, content)
    document_id = str(uuid.uuid4())
    chunks = chunk_segments(
        document_id=document_id,
        document_name=filename,
        file_type=ext.lstrip("."),
        segments=segments,
    )
    if not chunks:
        raise ValueError(f"Document '{filename}' produced zero indexable chunks.")

    embeddings = target_embedder.embed_texts([c.text for c in chunks])
    unique_sections: list[str] = []
    for c in chunks:
        if c.section_or_page not in unique_sections:
            unique_sections.append(c.section_or_page)

    doc_info = DocumentInfo(
        document_id=document_id,
        filename=filename,
        file_type=ext.lstrip("."),
        file_size_bytes=len(content),
        file_hash=file_hash,
        chunk_count=len(chunks),
        status="indexed",
        uploaded_at=datetime.now(timezone.utc).isoformat(),
        is_sample=is_sample,
        sections_or_pages=unique_sections,
    )

    return target_store.add_document(doc_info, chunks, embeddings)


def load_sample_policies_if_empty(
    policies_dir: Path | None = None,
    store: VectorStore | None = None,
    embedder: EmbeddingService | None = None,
) -> int:
    """Ingest sample demonstration policy files if the vector store is currently empty."""
    target_dir = Path(policies_dir or settings.policies_dir)
    target_store = store or vector_store
    target_embedder = embedder or embedding_service

    if target_store.total_documents() > 0:
        return 0

    if not target_dir.exists():
        return 0

    loaded_count = 0
    for file_path in sorted(target_dir.iterdir()):
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in settings.allowed_extensions:
            continue
        try:
            content = file_path.read_bytes()
            ingest_document_bytes(
                filename=file_path.name,
                content=content,
                is_sample=True,
                store=target_store,
                embedder=target_embedder,
            )
            loaded_count += 1
        except DuplicateDocumentError:
            continue
        except Exception as exc:
            logger.error("Failed to auto-load sample policy '%s': %s", file_path.name, exc)

    if loaded_count:
        logger.info("Auto-loaded %d demonstration policy documents into FAISS.", loaded_count)
    return loaded_count
