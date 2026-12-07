from fastapi import APIRouter, Query

from backend.models.precedent import PrecedentSearchResponse
from backend.services.precedents.indiankanoon import search_precedents

router = APIRouter(prefix="/precedents", tags=["Precedents"])


@router.get("/search", response_model=PrecedentSearchResponse)
async def search(
    q: str = Query(..., min_length=3, max_length=300, description="What to search for"),
    limit: int = Query(5, ge=1, le=10),
) -> PrecedentSearchResponse:
    """Court judgments related to a question or case (IndianKanoon)."""
    return await search_precedents(q, limit)
