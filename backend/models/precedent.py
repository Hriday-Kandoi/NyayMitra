"""Court judgments (precedents) returned to the app."""

from typing import List, Literal, Optional

from pydantic import BaseModel


class Precedent(BaseModel):
    id: str
    title: str
    court: Optional[str] = None
    date: Optional[str] = None
    snippet: str = ""
    url: str


class PrecedentSearchResponse(BaseModel):
    query: str
    source: Literal["indiankanoon", "sample"]
    results: List[Precedent]
