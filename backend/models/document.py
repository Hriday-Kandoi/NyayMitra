"""Shapes for document upload and plain-language summaries."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Deadline(BaseModel):
    date: Optional[str] = Field(None, description="Date as written in the document, or ISO date")
    description: str = Field(..., description="What has to happen by then")


class DocumentSummary(BaseModel):
    document_type: str = Field(..., description="e.g. FIR, summons, legal notice, court order")
    title: str = Field(..., description="Short title for the document")
    summary: str = Field(..., description="Plain-language explanation of what the document says")
    key_points: List[str] = Field(default_factory=list)
    parties: List[str] = Field(default_factory=list, description="People/organisations named and their role")
    deadlines: List[Deadline] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list, description="What the reader can do next")
    disclaimer: str = Field(..., description="Legal-information disclaimer")


class DocumentSummaryResponse(BaseModel):
    success: bool = True
    file_name: str
    language: Literal["en", "hi"]
    summary: DocumentSummary
