"""Document upload + summary tests (Gemini faked)."""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.core.config import config
from backend.main import app
from backend.services.ai import gemini
from backend.services.documents import summarizer

client = TestClient(app)

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20

GOOD = {
    "document_type": "Summons",
    "title": "Summons to appear, Saket District Court",
    "summary": "You are asked to appear in court.",
    "key_points": ["Section 138 NI Act"],
    "parties": ["Ravi Kumar: complainant"],
    "deadlines": [{"date": "2026-12-20", "description": "Appear before the court"}],
    "next_steps": ["Keep a copy of the cheque and bank memo"],
}


class FakeModels:
    def __init__(self, text):
        self.text = text
        self.calls = []

    async def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(text=self.text)


@pytest.fixture
def fake_gemini(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")

    def install(text):
        models = FakeModels(text)
        monkeypatch.setattr(gemini, "get_client", lambda: SimpleNamespace(aio=SimpleNamespace(models=models)))
        return models

    return install


def test_detects_type_from_bytes_not_header():
    assert summarizer.detect_mime_type(PDF, "image/png") == "application/pdf"
    assert summarizer.detect_mime_type(PNG, None) == "image/png"
    with pytest.raises(summarizer.DocumentError):
        summarizer.detect_mime_type(b"MZ\x90\x00 not a doc", "application/pdf")


def test_summarize_pdf(fake_gemini):
    models = fake_gemini(json.dumps(GOOD))
    res = client.post(
        "/documents/summarize",
        files={"file": ("summons.pdf", PDF, "application/pdf")},
        data={"language": "hi"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["language"] == "hi"
    assert body["summary"]["document_type"] == "Summons"
    assert body["summary"]["deadlines"][0]["date"] == "2026-12-20"
    assert body["summary"]["disclaimer"] == gemini.DISCLAIMER
    sent = models.calls[0]["contents"]
    assert sent[0].inline_data.mime_type == "application/pdf"
    assert "Hindi" in sent[1]


def test_rejects_unsupported_file(fake_gemini):
    fake_gemini(json.dumps(GOOD))
    res = client.post("/documents/summarize", files={"file": ("x.exe", b"MZ\x90\x00", "application/pdf")})
    assert res.status_code == 400
    assert "PDF" in res.json()["detail"]


def test_rejects_too_large(fake_gemini, monkeypatch):
    fake_gemini(json.dumps(GOOD))
    monkeypatch.setattr(summarizer, "MAX_BYTES", 10)
    res = client.post("/documents/summarize", files={"file": ("big.pdf", PDF, "application/pdf")})
    assert res.status_code == 400


def test_unusable_model_output_is_400(fake_gemini):
    fake_gemini("sorry, not json")
    res = client.post("/documents/summarize", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == 400


def test_bad_language_is_422(fake_gemini):
    fake_gemini(json.dumps(GOOD))
    res = client.post(
        "/documents/summarize",
        files={"file": ("a.pdf", PDF, "application/pdf")},
        data={"language": "fr"},
    )
    assert res.status_code == 422


def test_503_without_key(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    res = client.post("/documents/summarize", files={"file": ("a.pdf", PDF, "application/pdf")})
    assert res.status_code == 503
