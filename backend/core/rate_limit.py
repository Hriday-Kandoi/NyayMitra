"""Small sliding-window rate limiter for expensive routes.

State is per server instance, so on Vercel the real limit is per warm instance.
It still stops one user or script from running up the Gemini/IndianKanoon bill.
"""

import time
from collections import defaultdict, deque
from typing import Callable

from fastapi import Depends, HTTPException, Request

from backend.core.firebase import current_user


class RateLimit:
    def __init__(self, max_calls: int, window_seconds: float):
        self.max_calls = max_calls
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.max_calls:
            retry = int(self.window - (now - hits[0])) + 1
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please wait a moment and try again.",
                headers={"Retry-After": str(retry)},
            )
        hits.append(now)

    def reset(self) -> None:
        self._hits.clear()


def limited_user(limit: RateLimit) -> Callable:
    """Dependency: require a user (see current_user), then apply `limit` per user (or per IP)."""

    async def dependency(request: Request, uid: str = Depends(current_user)) -> str:
        key = uid if uid != "anonymous" else f"ip:{request.client.host if request.client else 'unknown'}"
        limit.check(key)
        return uid

    return dependency


CHAT_LIMIT = RateLimit(max_calls=20, window_seconds=60)
DOCUMENT_LIMIT = RateLimit(max_calls=5, window_seconds=60)
PRECEDENT_LIMIT = RateLimit(max_calls=30, window_seconds=60)
