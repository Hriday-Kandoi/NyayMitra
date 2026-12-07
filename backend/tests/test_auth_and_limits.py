"""Sign-in requirement and rate limits on the routes that cost money."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.core import firebase
from backend.core.config import config
from backend.core.rate_limit import CHAT_LIMIT, RateLimit
from backend.main import app
from backend.services.ai import gemini

client = TestClient(app)


@pytest.fixture
def fake_gemini(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "k")

    class Models:
        async def generate_content_stream(self, **kw):
            async def g():
                yield SimpleNamespace(text="ok")

            return g()

    monkeypatch.setattr(gemini, "get_client", lambda: SimpleNamespace(aio=SimpleNamespace(models=Models())))


@pytest.fixture
def firebase_on(monkeypatch):
    monkeypatch.setattr(firebase, "FIREBASE_ENABLED", True)

    def verify(token):
        if token != "good-token":
            raise firebase.auth.InvalidIdTokenError("bad", cause=None, http_response=None)
        return {"uid": "user-1"}

    monkeypatch.setattr(firebase.auth, "verify_id_token", verify)


def test_dev_without_firebase_allows_anonymous_chat(fake_gemini, monkeypatch):
    monkeypatch.setattr(config, "ENV", "development")
    assert client.post("/ai/chat", json={"message": "hi"}).status_code == 200


def test_production_without_firebase_refuses(fake_gemini, monkeypatch):
    monkeypatch.setattr(config, "ENV", "production")
    assert client.post("/ai/chat", json={"message": "hi"}).status_code == 503
    assert client.get("/precedents/search", params={"q": "bail"}).status_code == 503


def test_signed_in_required_when_firebase_on(fake_gemini, firebase_on):
    assert client.post("/ai/chat", json={"message": "hi"}).status_code == 401
    bad = {"Authorization": "Bearer nope"}
    assert client.post("/ai/chat", json={"message": "hi"}, headers=bad).status_code == 401
    good = {"Authorization": "Bearer good-token"}
    assert client.post("/ai/chat", json={"message": "hi"}, headers=good).status_code == 200


def test_chat_rate_limited_per_user(fake_gemini, firebase_on):
    good = {"Authorization": "Bearer good-token"}
    for _ in range(CHAT_LIMIT.max_calls):
        assert client.post("/ai/chat", json={"message": "hi"}, headers=good).status_code == 200
    res = client.post("/ai/chat", json={"message": "hi"}, headers=good)
    assert res.status_code == 429
    assert int(res.headers["Retry-After"]) >= 1


def test_rate_limit_window_slides(monkeypatch):
    limit = RateLimit(max_calls=1, window_seconds=10)
    now = [100.0]
    monkeypatch.setattr("backend.core.rate_limit.time.monotonic", lambda: now[0])
    limit.check("a")
    with pytest.raises(Exception):
        limit.check("a")
    limit.check("b")  # other users unaffected
    now[0] += 11
    limit.check("a")


def test_marketplace_bookings_accept_bearer_header(firebase_on, monkeypatch):
    from backend.routers import marketplace

    class Query:
        def where(self, *a, **k):
            return self

        def order_by(self, *a, **k):
            return self

        def stream(self):
            return []

    monkeypatch.setattr(marketplace, "db", SimpleNamespace(collection=lambda name: Query()))
    assert client.get("/marketplace/bookings").status_code == 401
    res = client.get("/marketplace/bookings", headers={"Authorization": "Bearer good-token"})
    assert res.status_code == 200
