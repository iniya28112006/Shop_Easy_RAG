"""Document management API endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.schemas import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentUploadResponse,
)
from app.services.document_processor import DocumentValidationError
from app.services.ingestion_service import ingest_document_bytes
from app.services.vector_store import DuplicateDocumentError, vector_store
from app.utils.config import logger, settings

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    """Upload a policy document (PDF, DOCX, TXT) and index it into FAISS."""
    safe_filename = Path(file.filename or "").name
    if not safe_filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A valid filename is required.",
        )

    content = await file.read()
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"File exceeds maximum allowed size of {settings.max_file_size_mb} MB."
            ),
        )

    try:
        doc_info = ingest_document_bytes(
            filename=safe_filename,
            content=content,
            is_sample=False,
        )
    except DuplicateDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error indexing document '%s'", safe_filename)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {exc}",
        ) from exc

    # Persist copy of uploaded file on disk for auditability
    upload_path = settings.uploads_dir / f"{doc_info.document_id}_{safe_filename}"
    try:
        upload_path.write_bytes(content)
    except Exception as exc:
        logger.warning("Could not save raw upload copy '%s': %s", upload_path, exc)

    return DocumentUploadResponse(
        message=f"Document '{doc_info.filename}' indexed successfully ({doc_info.chunk_count} chunks).",
        document=doc_info,
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents() -> DocumentListResponse:
    """List all indexed policy documents and total chunk counts."""
    docs = vector_store.list_documents()
    return DocumentListResponse(
        documents=docs,
        total_documents=len(docs),
        total_chunks=vector_store.total_chunks(),
    )


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(document_id: str) -> DocumentDeleteResponse:
    """Delete a document and purge its vector entries from FAISS."""
    result = vector_store.delete_document(document_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found.",
        )

    filename, deleted_chunks = result
    # Remove saved raw upload copy if present
    for leftover in settings.uploads_dir.glob(f"{document_id}_*"):
        try:
            leftover.unlink(missing_ok=True)
        except Exception:
            pass

    return DocumentDeleteResponse(
        message=f"Document '{filename}' and {deleted_chunks} associated vector chunks removed.",
        document_id=document_id,
        filename=filename,
        deleted_chunks=deleted_chunks,
    )
