from fastapi import APIRouter, Depends, Query

from backend.core.rate_limit import PRECEDENT_LIMIT, limited_user

from backend.models.precedent import PrecedentSearchResponse
from backend.services.precedents.indiankanoon import search_precedents

router = APIRouter(prefix="/precedents", tags=["Precedents"])


@router.get("/search", response_model=PrecedentSearchResponse)
async def search(
    q: str = Query(..., min_length=3, max_length=300, description="What to search for"),
    limit: int = Query(5, ge=1, le=10),
    uid: str = Depends(limited_user(PRECEDENT_LIMIT)),
) -> PrecedentSearchResponse:
    """Court judgments related to a question or case (IndianKanoon)."""
    return await search_precedents(q, limit)
