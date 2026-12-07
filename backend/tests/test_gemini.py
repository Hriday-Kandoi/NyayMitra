"""Gemini service and /ai/chat tests. The Gemini client is faked; no network or key needed."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.core.config import config
from backend.main import app
from backend.services.ai import gemini


class FakeModels:
    def __init__(self, chunks, json_text="{}"):
        self.chunks = chunks
        self.json_text = json_text
        self.calls = []

    async def generate_content_stream(self, **kwargs):
        self.calls.append(kwargs)

        async def gen():
            for c in self.chunks:
                yield SimpleNamespace(text=c)

        return gen()

    async def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(text=self.json_text)


def install_fake(monkeypatch, chunks, json_text="{}"):
    models = FakeModels(chunks, json_text)
    fake = SimpleNamespace(aio=SimpleNamespace(models=models))
    monkeypatch.setattr(gemini, "get_client", lambda: fake)
    return models


async def collect(gen):
    return "".join([c async for c in gen])


async def test_appends_disclaimer_when_missing(monkeypatch):
    install_fake(monkeypatch, ["Section 438 ", "covers anticipatory bail."])
    out = await collect(gemini.chat_with_gemini("What is anticipatory bail?"))
    assert out.startswith("Section 438 covers anticipatory bail.")
    assert out.endswith(gemini.DISCLAIMER)


async def test_does_not_duplicate_disclaimer(monkeypatch):
    install_fake(monkeypatch, ["Answer.\n\n", gemini.DISCLAIMER])
    out = await collect(gemini.chat_with_gemini("q"))
    assert out.count(gemini.DISCLAIMER) == 1


async def test_history_roles_and_model(monkeypatch):
    models = install_fake(monkeypatch, ["ok"])
    history = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
    ]
    await collect(gemini.chat_with_gemini("next", conversation_history=history))
    call = models.calls[0]
    assert call["model"] == config.GEMINI_MODEL
    assert [c.role for c in call["contents"]] == ["user", "model", "user"]
    assert call["contents"][-1].parts[0].text == "next"


async def test_generate_json_parses_and_tolerates_garbage(monkeypatch):
    install_fake(monkeypatch, [], json_text='{"caseStrength": "moderate"}')
    assert await gemini.generate_json("p") == {"caseStrength": "moderate"}
    install_fake(monkeypatch, [], json_text="not json")
    assert await gemini.generate_json("p") == {}


def test_chat_endpoint_streams_with_disclaimer(monkeypatch):
    install_fake(monkeypatch, ["Hello ", "there."])
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")
    client = TestClient(app)
    res = client.post(
        "/ai/chat",
        json={"message": "hi", "conversation_history": [{"role": "user", "content": "earlier"}]},
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/plain")
    assert res.text.startswith("Hello there.")
    assert res.text.endswith(gemini.DISCLAIMER)


def test_chat_endpoint_503_without_key(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    res = TestClient(app).post("/ai/chat", json={"message": "hi"})
    assert res.status_code == 503


def test_health():
    assert TestClient(app).get("/health").json()["status"] == "ok"
