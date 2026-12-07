from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from backend.core.config import config
from backend.core.rate_limit import DOCUMENT_LIMIT, limited_user
from backend.models.document import DocumentSummaryResponse
from backend.services.documents.summarizer import MAX_BYTES, DocumentError, summarize_upload

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/summarize", response_model=DocumentSummaryResponse)
async def summarize(
    file: UploadFile = File(...),
    language: Literal["en", "hi"] = Form("en"),
    uid: str = Depends(limited_user(DOCUMENT_LIMIT)),
) -> DocumentSummaryResponse:
    """Upload a PDF or image of a legal document; get a plain-language summary."""
    if not config.GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="Gemini API key not configured")

    data = await file.read(MAX_BYTES + 1)
    try:
        summary = await summarize_upload(data, file.content_type, language)
    except DocumentError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return DocumentSummaryResponse(
        file_name=file.filename or "document",
        language=language,
        summary=summary,
    )
