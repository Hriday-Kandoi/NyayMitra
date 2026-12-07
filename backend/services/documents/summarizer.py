"""Validate an uploaded legal document and get a plain-language summary from Gemini."""

from typing import Optional

from pydantic import ValidationError

from backend.models.document import DocumentSummary
from backend.services.ai.gemini import DISCLAIMER, summarize_document

MAX_BYTES = 4 * 1024 * 1024  # 4 MB: Vercel caps request bodies at 4.5 MB

ALLOWED_TYPES = {
    "application/pdf": b"%PDF",
    "image/png": b"\x89PNG",
    "image/jpeg": b"\xff\xd8\xff",
    "image/webp": b"RIFF",
}


class DocumentError(ValueError):
    """Upload rejected; message is safe to show the user."""


def detect_mime_type(data: bytes, declared: Optional[str]) -> str:
    """Trust the file's magic bytes, not the browser's declared type."""
    for mime, magic in ALLOWED_TYPES.items():
        if data.startswith(magic):
            if mime == "image/webp" and data[8:12] != b"WEBP":
                continue
            return mime
    raise DocumentError("Only PDF, JPG, PNG or WEBP files are supported.")


def validate_upload(data: bytes, declared_type: Optional[str]) -> str:
    if not data:
        raise DocumentError("The file is empty.")
    if len(data) > MAX_BYTES:
        raise DocumentError("The file is larger than 4 MB.")
    return detect_mime_type(data, declared_type)


async def summarize_upload(data: bytes, declared_type: Optional[str], language: str) -> DocumentSummary:
    mime_type = validate_upload(data, declared_type)
    raw = await summarize_document(data, mime_type, language)
    raw["disclaimer"] = DISCLAIMER
    try:
        return DocumentSummary(**raw)
    except ValidationError:
        raise DocumentError("Could not read this document. Try a clearer scan or a PDF.")
