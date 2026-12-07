"""IndianKanoon precedent search (HTTP faked) and chat grounding."""

from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.core.config import config
from backend.main import app
from backend.services.ai import gemini
from backend.services.precedents import indiankanoon as ik

client = TestClient(app)

IK_PAYLOAD = {
    "found": "2 - 2 of 2",
    "docs": [
        {
            "tid": 1234567,
            "title": "Arnesh Kumar vs State Of Bihar &amp; Anr on 2 July, 2014",
            "headline": "no <b>arrest</b> should be made only because the offence is non-bailable",
            "docsource": "Supreme Court of India",
            "publishdate": "2014-07-02",
        },
        {"tid": None, "title": "broken row"},
    ],
}


@pytest.fixture(autouse=True)
def clear_cache():
    ik._cache.clear()
    yield
    ik._cache.clear()


def fake_ik(monkeypatch, handler):
    real = httpx.AsyncClient
    monkeypatch.setattr(
        ik.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw)
    )


def test_parse_strips_html_and_builds_links():
    [p] = ik.parse_results(IK_PAYLOAD, 5)
    assert p.title == "Arnesh Kumar vs State Of Bihar & Anr on 2 July, 2014"
    assert p.snippet == "no arrest should be made only because the offence is non-bailable"
    assert p.url == "https://indiankanoon.org/doc/1234567/"


def test_samples_without_token(monkeypatch):
    monkeypatch.setattr(config, "INDIANKANOON_API_TOKEN", "")
    res = client.get("/precedents/search", params={"q": "cheque bounce 138 notice"})
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "sample"
    assert body["results"][0]["id"] == "sample-dashrath"


def test_live_search_sends_token_and_caches(monkeypatch):
    monkeypatch.setattr(config, "INDIANKANOON_API_TOKEN", "tok")
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=IK_PAYLOAD)

    fake_ik(monkeypatch, handler)
    for _ in range(2):
        body = client.get("/precedents/search", params={"q": "arrest 498A"}).json()
        assert body["source"] == "indiankanoon"
        assert body["results"][0]["id"] == "1234567"
    assert len(calls) == 1
    assert calls[0].method == "POST"
    assert calls[0].headers["Authorization"] == "Token tok"
    assert calls[0].url.params["formInput"] == "arrest 498A"


def test_live_search_failure_falls_back_to_samples(monkeypatch):
    monkeypatch.setattr(config, "INDIANKANOON_API_TOKEN", "tok")
    fake_ik(monkeypatch, lambda request: httpx.Response(403, json={"errmsg": "bad token"}))
    body = client.get("/precedents/search", params={"q": "anticipatory bail"}).json()
    assert body["source"] == "sample"
    assert body["results"][0]["id"] == "sample-sibbia"


def test_query_validation():
    assert client.get("/precedents/search", params={"q": "a"}).status_code == 422


def test_chat_is_grounded_in_precedents_when_token_set(monkeypatch):
    monkeypatch.setattr(config, "INDIANKANOON_API_TOKEN", "tok")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "k")
    fake_ik(monkeypatch, lambda request: httpx.Response(200, json=IK_PAYLOAD))
    seen = {}

    class Models:
        async def generate_content_stream(self, **kw):
            seen["system"] = kw["config"].system_instruction

            async def g():
                yield SimpleNamespace(text="ok")

            return g()

    monkeypatch.setattr(gemini, "get_client", lambda: SimpleNamespace(aio=SimpleNamespace(models=Models())))
    res = client.post("/ai/chat", json={"message": "Can police arrest me for 498A?"})
    assert res.status_code == 200
    assert "RELATED JUDGMENTS" in seen["system"]
    assert "indiankanoon.org/doc/1234567" in seen["system"]


async def test_grounding_never_raises(monkeypatch):
    monkeypatch.setattr(config, "INDIANKANOON_API_TOKEN", "tok")

    async def boom(*a, **k):
        raise RuntimeError("network down")

    monkeypatch.setattr(ik, "precedent_context", boom)
    assert await ik.grounding_for_chat("anything here") == ""
