"""Firebase setup, auth dependency and Firestore usage in the case routes (no real Firebase)."""

from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from backend.core import firebase
from backend.core.config import config
from backend.main import app
from backend.routers import case as case_router

client = TestClient(app)


def _pem_key() -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


def test_no_credentials_means_mock_mode(monkeypatch):
    monkeypatch.setattr(config, "FIREBASE_SERVICE_ACCOUNT_KEY_PATH", "")
    monkeypatch.setattr(config, "FIREBASE_CLIENT_EMAIL", "")
    monkeypatch.setattr(config, "FIREBASE_PRIVATE_KEY", "")
    assert firebase._build_credentials() is None


def test_credentials_from_env_vars(monkeypatch):
    monkeypatch.setattr(config, "FIREBASE_SERVICE_ACCOUNT_KEY_PATH", "")
    monkeypatch.setattr(config, "FIREBASE_PROJECT_ID", "nyaymitra-test")
    monkeypatch.setattr(config, "FIREBASE_CLIENT_EMAIL", "svc@nyaymitra-test.iam.gserviceaccount.com")
    monkeypatch.setattr(config, "FIREBASE_PRIVATE_KEY", _pem_key())
    cred = firebase._build_credentials()
    assert cred is not None
    assert cred.project_id == "nyaymitra-test"


def test_missing_auth_header_is_401():
    assert client.get("/api/cases").status_code == 401


def test_bad_auth_header_format_is_401():
    res = client.get("/api/cases", headers={"Authorization": "Token abc"})
    assert res.status_code == 401


def test_valid_header_without_firebase_is_503():
    res = client.get("/api/cases", headers={"Authorization": "Bearer abc"})
    assert res.status_code == 503


def test_case_crud_routes_registered_once():
    routes = [(r.path, tuple(sorted(r.methods or []))) for r in app.routes]
    assert len(routes) == len(set(routes))


class FakeDoc:
    def __init__(self, data):
        self.id = "case1"
        self._data = data
        self.exists = data is not None  # Firestore exposes `exists` as a property

    def to_dict(self):
        return dict(self._data)


class FakeRef:
    def __init__(self, data):
        self._data = data

    def collection(self, _name):
        return self

    def document(self, _id):
        return self

    def get(self):
        return FakeDoc(self._data)


@pytest.fixture
def signed_in():
    app.dependency_overrides[firebase.verify_firebase_token] = lambda: "user1"
    yield
    app.dependency_overrides.clear()


CASE = {
    "cnr_number": "DLHC010012342024",
    "case_type": "Civil",
    "filing_number": "CS/1/2024",
    "filing_date": "2024-01-10",
    "court_name": "Delhi High Court",
    "petitioner": "A",
    "respondent": "B",
    "status": "Pending",
}


def test_get_case_found(monkeypatch, signed_in):
    monkeypatch.setattr(case_router, "db", FakeRef(CASE))
    res = client.get("/api/cases/case1")
    assert res.status_code == 200
    assert res.json()["cnr_number"] == CASE["cnr_number"]


def test_get_case_missing_is_404(monkeypatch, signed_in):
    monkeypatch.setattr(case_router, "db", FakeRef(None))
    assert client.get("/api/cases/nope").status_code == 404


class CreateRef(FakeRef):
    """Fake for POST /api/cases: remembers what was set per document id."""

    def __init__(self):
        super().__init__(None)
        self.saved = {}
        self._id = None

    def document(self, doc_id):
        self._id = doc_id
        return self

    def get(self):
        return FakeDoc(self.saved.get(self._id))

    def set(self, data):
        self.saved[self._id] = data

    @property
    def id(self):
        return self._id


def test_tracking_same_case_twice_is_409(monkeypatch, signed_in):
    ref = CreateRef()
    monkeypatch.setattr(case_router, "db", ref)
    body = dict(CASE, cnr_number="dlhc010012342024 ")
    first = client.post("/api/cases", json=body)
    assert first.status_code == 200, first.text
    assert first.json()["id"] == "DLHC010012342024"
    assert client.post("/api/cases", json=body).status_code == 409


def test_mock_case_always_has_upcoming_hearing():
    from datetime import date

    from backend.services.case.ecourts import get_mock_case

    mock = get_mock_case("X")
    assert date.fromisoformat(mock.next_hearing_date) > date.today()
