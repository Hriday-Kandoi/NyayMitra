"""Precedent search via the IndianKanoon API, with a small sample set when no token is set.

API: POST https://api.indiankanoon.org/search/?formInput=<q>&pagenum=0
     header Authorization: Token <INDIANKANOON_API_TOKEN>
Each search costs money on IndianKanoon, so results are cached in-process.
"""

import html
import logging
import re
import time
from typing import Optional

import httpx

from backend.core.config import config
from backend.models.precedent import Precedent, PrecedentSearchResponse

logger = logging.getLogger("nyaymitra.precedents")

API_URL = "https://api.indiankanoon.org/search/"
DOC_URL = "https://indiankanoon.org/doc/{tid}/"
SEARCH_URL = "https://indiankanoon.org/search/?formInput={q}"
CACHE_TTL_SECONDS = 6 * 60 * 60
_cache: dict[str, tuple[float, list[Precedent]]] = {}

_TAG_RE = re.compile(r"<[^>]+>")


def clean(text: Optional[str]) -> str:
    """Strip IndianKanoon's HTML highlighting and collapse whitespace."""
    if not text:
        return ""
    return " ".join(html.unescape(_TAG_RE.sub("", text)).split())


def parse_results(payload: dict, limit: int) -> list[Precedent]:
    results = []
    for doc in payload.get("docs", [])[:limit]:
        tid = doc.get("tid")
        title = clean(doc.get("title"))
        if not tid or not title:
            continue
        results.append(
            Precedent(
                id=str(tid),
                title=title,
                court=clean(doc.get("docsource")) or None,
                date=doc.get("publishdate"),
                snippet=clean(doc.get("headline")),
                url=DOC_URL.format(tid=tid),
            )
        )
    return results


# Landmark judgments shown when IndianKanoon is not connected. Links open an
# IndianKanoon search for the case name, so nothing here depends on a doc id.
SAMPLE_PRECEDENTS: list[tuple[set[str], Precedent]] = [
    (
        {"bail", "anticipatory", "arrest", "438"},
        Precedent(
            id="sample-sibbia",
            title="Gurbaksh Singh Sibbia v. State of Punjab (1980)",
            court="Supreme Court of India",
            snippet="Constitution Bench on the scope of anticipatory bail; courts should not read restrictions into the provision.",
            url=SEARCH_URL.format(q="Gurbaksh+Singh+Sibbia+v+State+of+Punjab"),
        ),
    ),
    (
        {"arrest", "bail", "498a", "dowry", "police", "41"},
        Precedent(
            id="sample-arnesh",
            title="Arnesh Kumar v. State of Bihar (2014)",
            court="Supreme Court of India",
            snippet="Police must not arrest automatically for offences punishable up to 7 years; a checklist and reasons are required.",
            url=SEARCH_URL.format(q="Arnesh+Kumar+v+State+of+Bihar"),
        ),
    ),
    (
        {"fir", "police", "complaint", "register", "154"},
        Precedent(
            id="sample-lalita",
            title="Lalita Kumari v. Govt. of Uttar Pradesh (2013)",
            court="Supreme Court of India",
            snippet="Registering an FIR is mandatory when information discloses a cognizable offence.",
            url=SEARCH_URL.format(q="Lalita+Kumari+v+Govt+of+UP"),
        ),
    ),
    (
        {"arrest", "custody", "police", "rights", "detention"},
        Precedent(
            id="sample-dkbasu",
            title="D.K. Basu v. State of West Bengal (1997)",
            court="Supreme Court of India",
            snippet="Guidelines every police officer must follow when arresting or detaining a person.",
            url=SEARCH_URL.format(q="D.K.+Basu+v+State+of+West+Bengal"),
        ),
    ),
    (
        {"cheque", "bounce", "138", "negotiable", "dishonour"},
        Precedent(
            id="sample-dashrath",
            title="Dashrath Rupsingh Rathod v. State of Maharashtra (2014)",
            court="Supreme Court of India",
            snippet="Territorial jurisdiction for cheque dishonour complaints under Section 138 of the Negotiable Instruments Act.",
            url=SEARCH_URL.format(q="Dashrath+Rupsingh+Rathod+v+State+of+Maharashtra"),
        ),
    ),
]


def sample_search(query: str, limit: int) -> list[Precedent]:
    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    scored = [(len(tags & words), p) for tags, p in SAMPLE_PRECEDENTS]
    return [p for score, p in sorted(scored, key=lambda x: -x[0]) if score > 0][:limit]


async def search_precedents(query: str, limit: int = 5) -> PrecedentSearchResponse:
    query = " ".join(query.split())[:300]
    if not config.INDIANKANOON_API_TOKEN:
        return PrecedentSearchResponse(query=query, source="sample", results=sample_search(query, limit))

    key = f"{query.lower()}|{limit}"
    cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < CACHE_TTL_SECONDS:
        return PrecedentSearchResponse(query=query, source="indiankanoon", results=cached[1])

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                API_URL,
                params={"formInput": query, "pagenum": 0},
                headers={
                    "Authorization": f"Token {config.INDIANKANOON_API_TOKEN}",
                    "Accept": "application/json",
                },
            )
            res.raise_for_status()
            results = parse_results(res.json(), limit)
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("IndianKanoon search failed, using samples: %s", exc)
        return PrecedentSearchResponse(query=query, source="sample", results=sample_search(query, limit))

    _cache[key] = (time.monotonic(), results)
    return PrecedentSearchResponse(query=query, source="indiankanoon", results=results)


async def precedent_context(query: str, limit: int = 3) -> str:
    """Short text block of related judgments to ground the AI, or '' if none."""
    response = await search_precedents(query, limit)
    if not response.results:
        return ""
    lines = [f"- {p.title} ({p.court or 'court not stated'}): {p.snippet} [{p.url}]" for p in response.results]
    return (
        "\n\nRELATED JUDGMENTS (cite only if relevant; do not invent others):\n" + "\n".join(lines) + "\n"
    )


async def grounding_for_chat(message: str) -> str:
    """Related real judgments for the chat prompt. Only with a live IndianKanoon token
    (samples are not used to ground answers); never raises."""
    if not config.INDIANKANOON_API_TOKEN or len(message.strip()) < 3:
        return ""
    try:
        return await precedent_context(message)
    except Exception as exc:  # grounding is optional; the answer must still go out
        logger.warning("Precedent grounding skipped: %s", exc)
        return ""
