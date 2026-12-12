"""Document validation, text extraction (PDF/DOCX/TXT), cleaning, and chunking."""

from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.utils.config import settings


class DocumentValidationError(ValueError):
    """Raised when an uploaded document fails validation or text extraction."""


@dataclass
class ExtractedSegment:
    """A logical text segment paired with its source page or section label."""

    section_or_page: str
    text: str


@dataclass
class TextChunk:
    """A chunk ready for embedding and FAISS indexing."""

    chunk_id: str
    document_id: str
    document_name: str
    file_type: str
    chunk_index: int
    section_or_page: str
    text: str


_HEADING_PATTERN = re.compile(
    r"^(?:#{1,4}\s+.+|(?:\d+(?:\.\d+)*)[.)]\s+[A-Z][^\n]{2,80}|(?:SECTION|Article)\s+\d+[:.\-\s]+.+|[A-Z][A-Z0-9\s,&/\-]{4,65})$"
)


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def clean_text(raw_text: str) -> str:
    """Normalize whitespace and strip control characters while preserving paragraph breaks."""
    if not raw_text:
        return ""
    text = raw_text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    # Collapse horizontal whitespace on each line
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: list[str] = []
    blank_run = 0
    for line in lines:
        if not line:
            blank_run += 1
            if blank_run <= 1:
                cleaned_lines.append("")
        else:
            blank_run = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def _detect_heading(line: str) -> str | None:
    stripped = line.strip().lstrip("#").strip()
    if not stripped or len(stripped) > 85:
        return None
    if _HEADING_PATTERN.match(line.strip()):
        return stripped
    return None


def validate_file_metadata(filename: str, content: bytes) -> str:
    """Validate file name, extension, non-empty payload, and max size. Returns normalized extension."""
    if not filename or not filename.strip():
        raise DocumentValidationError("Filename must not be empty.")

    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extensions:
        allowed = ", ".join(settings.allowed_extensions)
        raise DocumentValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed types: {allowed}."
        )

    if not content:
        raise DocumentValidationError("Uploaded file is empty (0 bytes).")

    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise DocumentValidationError(
            f"File size ({len(content) / (1024 * 1024):.2f} MB) exceeds maximum limit of "
            f"{settings.max_file_size_mb} MB."
        )

    return ext


def _join_pdf_lines(lines: list[str]) -> str:
    """Unwrap soft PDF line breaks while preserving headings, bullets, and paragraph breaks."""
    blocks: list[str] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            if blocks and blocks[-1] != "":
                blocks.append("")
            continue

        is_structural = bool(
            _detect_heading(line)
            or re.match(r"^(?:[-•*]|\d+[.)])\s+", line)
        )
        if not blocks or blocks[-1] == "" or is_structural or _detect_heading(blocks[-1]):
            blocks.append(line)
        else:
            blocks[-1] = f"{blocks[-1]} {line}"
    return "\n".join(blocks).strip()


def _extract_pdf_segments(content: bytes) -> list[ExtractedSegment]:
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError(f"Unreadable or corrupted PDF file: {exc}") from exc

    if reader.is_encrypted:
        try:
            decrypt_result = reader.decrypt("")
            if decrypt_result == 0:
                raise DocumentValidationError("Encrypted PDF files cannot be processed.")
        except DocumentValidationError:
            raise
        except Exception as exc:
            raise DocumentValidationError("Encrypted PDF files cannot be processed.") from exc

    segments: list[ExtractedSegment] = []
    for page_idx, page in enumerate(reader.pages, start=1):
        try:
            raw_page_text = page.extract_text() or ""
        except Exception:
            raw_page_text = ""

        cleaned_page = clean_text(raw_page_text)
        if not cleaned_page:
            continue

        current_heading: str | None = None
        buffer: list[str] = []
        for line in cleaned_page.split("\n"):
            heading = _detect_heading(line)
            if heading and buffer:
                label = (
                    f"Page {page_idx} ({current_heading})"
                    if current_heading
                    else f"Page {page_idx}"
                )
                segments.append(
                    ExtractedSegment(section_or_page=label, text=_join_pdf_lines(buffer))
                )
                buffer = [line]
                current_heading = heading
            else:
                if heading and not current_heading:
                    current_heading = heading
                buffer.append(line)

        if buffer:
            label = (
                f"Page {page_idx} ({current_heading})"
                if current_heading
                else f"Page {page_idx}"
            )
            segments.append(
                ExtractedSegment(section_or_page=label, text=_join_pdf_lines(buffer))
            )

    return segments


def _extract_docx_segments(content: bytes) -> list[ExtractedSegment]:
    try:
        doc = DocxDocument(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError(f"Unreadable or corrupted DOCX file: {exc}") from exc

    segments: list[ExtractedSegment] = []
    current_section = "General Policy"
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer
        joined = clean_text("\n".join(buffer))
        if joined:
            segments.append(ExtractedSegment(section_or_page=f"Section: {current_section}", text=joined))
        buffer = []

    for para in doc.paragraphs:
        text = clean_text(para.text)
        if not text:
            continue
        style_name = (para.style.name or "").lower() if para.style else ""
        heading = _detect_heading(text)
        if "heading" in style_name or (heading and len(text) < 85):
            flush()
            current_section = text.lstrip("#").strip()
            buffer.append(text)
        else:
            buffer.append(text)

    # Also extract table contents if present
    for table_idx, table in enumerate(doc.tables, start=1):
        table_rows: list[str] = []
        for row in table.rows:
            cells = [clean_text(cell.text) for cell in row.cells]
            row_text = " | ".join(c for c in cells if c)
            if row_text:
                table_rows.append(row_text)
        if table_rows:
            flush()
            segments.append(
                ExtractedSegment(
                    section_or_page=f"Section: {current_section} (Table {table_idx})",
                    text="\n".join(table_rows),
                )
            )

    flush()
    return segments


def _extract_txt_segments(content: bytes) -> list[ExtractedSegment]:
    decoded: str | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            decoded = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        raise DocumentValidationError("Unable to decode TXT file with supported text encodings.")

    cleaned = clean_text(decoded)
    if not cleaned:
        return []

    segments: list[ExtractedSegment] = []
    current_section = "Overview"
    buffer: list[str] = []

    for line in cleaned.split("\n"):
        heading = _detect_heading(line)
        if heading:
            if buffer:
                body = clean_text("\n".join(buffer))
                if body:
                    segments.append(
                        ExtractedSegment(section_or_page=f"Section: {current_section}", text=body)
                    )
                buffer = []
            current_section = heading
            buffer.append(line.lstrip("#").strip())
        else:
            buffer.append(line)

    if buffer:
        body = clean_text("\n".join(buffer))
        if body:
            segments.append(
                ExtractedSegment(section_or_page=f"Section: {current_section}", text=body)
            )

    return segments


def extract_segments(filename: str, content: bytes) -> tuple[str, list[ExtractedSegment]]:
    """Validate and extract cleaned text segments with page/section metadata."""
    ext = validate_file_metadata(filename, content)

    if ext == ".pdf":
        segments = _extract_pdf_segments(content)
    elif ext == ".docx":
        segments = _extract_docx_segments(content)
    elif ext == ".txt":
        segments = _extract_txt_segments(content)
    else:
        raise DocumentValidationError(f"Unsupported file extension: {ext}")

    non_empty_segments = [s for s in segments if clean_text(s.text)]
    if not non_empty_segments:
        raise DocumentValidationError(
            f"No readable text could be extracted from '{filename}'."
        )

    return ext, non_empty_segments


def _split_long_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text cleanly at paragraph, sentence, or word boundaries with overlap."""
    if len(text) <= chunk_size:
        return [text]

    # Split into paragraphs first, then sentences if a paragraph exceeds chunk_size
    units: list[str] = []
    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        if len(para) <= chunk_size:
            units.append(para)
        else:
            sentences = re.split(r"(?<=[.!?])\s+|\n", para)
            for sent in sentences:
                sent = sent.strip()
                if not sent:
                    continue
                if len(sent) <= chunk_size:
                    units.append(sent)
                else:
                    # Hard word-boundary split for unusually long unbroken text
                    words = sent.split(" ")
                    cur = ""
                    for word in words:
                        candidate = f"{cur} {word}".strip() if cur else word
                        if len(candidate) <= chunk_size:
                            cur = candidate
                        else:
                            if cur:
                                units.append(cur)
                            cur = word[:chunk_size]
                    if cur:
                        units.append(cur)

    chunks: list[str] = []
    current = ""
    for unit in units:
        separator = "\n" if current else ""
        if len(current) + len(separator) + len(unit) <= chunk_size:
            current = f"{current}{separator}{unit}" if current else unit
        else:
            if current:
                chunks.append(current.strip())
                # Preserve trailing overlap words/characters for context continuity
                overlap_text = current[-chunk_overlap:].strip() if chunk_overlap > 0 else ""
                # Trim overlap back to first whitespace so we don't start mid-word
                if overlap_text and " " in overlap_text:
                    overlap_text = overlap_text[overlap_text.find(" ") + 1 :].strip()
                if overlap_text and len(overlap_text) + 1 + len(unit) <= chunk_size:
                    current = f"{overlap_text}\n{unit}"
                else:
                    current = unit
            else:
                current = unit

    if current.strip():
        chunks.append(current.strip())

    return chunks


def chunk_segments(
    document_id: str,
    document_name: str,
    file_type: str,
    segments: list[ExtractedSegment],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[TextChunk]:
    """Convert extracted segments into indexed TextChunk objects."""
    size = chunk_size or settings.chunk_size
    overlap = chunk_overlap if chunk_overlap is not None else settings.chunk_overlap

    chunks: list[TextChunk] = []
    chunk_idx = 0

    for seg in segments:
        # Prefix segment heading context if not already repeated in text
        pieces = _split_long_text(seg.text, chunk_size=size, chunk_overlap=overlap)
        for piece in pieces:
            chunks.append(
                TextChunk(
                    chunk_id=f"{document_id}::chunk_{chunk_idx}",
                    document_id=document_id,
                    document_name=document_name,
                    file_type=file_type,
                    chunk_index=chunk_idx,
                    section_or_page=seg.section_or_page,
                    text=piece,
                )
            )
            chunk_idx += 1

    return chunks
