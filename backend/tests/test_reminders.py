"""Hearing reminders: settings API, daily job and cron protection (fake Firestore, no email)."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.core import firebase
from backend.core.config import config
from backend.main import app
from backend.services.alerts import reminders

client = TestClient(app)


class Doc:
    def __init__(self, store, path):
        self.store, self.path = store, path

    @property
    def id(self):
        return self.path[-1]

    @property
    def exists(self):
        return self.path in self.store

    def get(self):
        return self

    def to_dict(self):
        return dict(self.store.get(self.path, {}))

    def set(self, data):
        self.store[self.path] = dict(data)

    def collection(self, name):
        return Col(self.store, self.path + (name,))


class Col:
    def __init__(self, store, path):
        self.store, self.path = store, path

    def document(self, doc_id):
        return Doc(self.store, self.path + (doc_id,))

    def stream(self):
        n = len(self.path)
        ids = sorted({p[n] for p in self.store if len(p) > n and p[:n] == self.path})
        return [Doc(self.store, self.path + (i,)) for i in ids]


class FakeDB:
    def __init__(self):
        self.store = {}

    def collection(self, name):
        return Col(self.store, (name,))


@pytest.fixture
def db(monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr("backend.routers.alerts.get_db", lambda: fake)
    return fake


@pytest.fixture
def emails(monkeypatch):
    sent = []

    async def fake_send(to, subject, body):
        sent.append((to, subject, body))
        return True

    monkeypatch.setattr(reminders, "send_email", fake_send)
    return sent


def add_user(db, uid, settings, cases):
    db.store[("users", uid)] = {"name": uid}
    if settings is not None:
        db.store[("users", uid, "settings", "alerts")] = settings
    for cid, case in cases.items():
        db.store[("users", uid, "cases", cid)] = case


TODAY = date(2026, 12, 7)


@pytest.mark.parametrize(
    "value,expected",
    [("2026-12-08", date(2026, 12, 8)), ("08-12-2026", date(2026, 12, 8)), ("8 Dec 2026", date(2026, 12, 8)), ("soon", None), (None, None)],
)
def test_parse_hearing_date(value, expected):
    assert reminders.parse_hearing_date(value) == expected


async def test_sends_once_for_matching_days(db, emails):
    add_user(
        db,
        "u1",
        {"email_enabled": True, "email": "u1@example.com", "days_before": [1, 3]},
        {
            "c1": {"next_hearing_date": "2026-12-08", "filing_number": "CS/1/2026", "court_name": "Saket"},
            "c2": {"next_hearing_date": "2026-12-10"},
            "c3": {"next_hearing_date": "2026-12-09"},
            "c4": {"next_hearing_date": "not set"},
        },
    )
    add_user(db, "u2", {"email_enabled": False, "email": "u2@example.com"}, {"x": {"next_hearing_date": "2026-12-08"}})
    add_user(db, "u3", None, {"x": {"next_hearing_date": "2026-12-08"}})

    first = await reminders.run_reminders(db, today=TODAY)
    assert (first.users_checked, first.reminders_sent) == (1, 2)
    subjects = sorted(e[1] for e in emails)
    assert subjects[0].startswith("Hearing in 3 days")
    assert subjects[1].startswith("Hearing tomorrow: CS/1/2026")
    assert all("not legal advice" in e[2] for e in emails)

    second = await reminders.run_reminders(db, today=TODAY)
    assert (second.reminders_sent, second.skipped_already_sent) == (0, 2)
    assert len(emails) == 2


def test_cron_route_requires_secret(db, emails, monkeypatch):
    monkeypatch.setattr(config, "CRON_SECRET", "s3cret")
    assert client.get("/alerts/run").status_code == 401
    assert client.get("/alerts/run", headers={"Authorization": "Bearer wrong"}).status_code == 401
    res = client.get("/alerts/run", headers={"Authorization": "Bearer s3cret"})
    assert res.status_code == 200
    assert res.json()["users_checked"] == 0


def test_cron_route_closed_when_secret_unset(db, monkeypatch):
    monkeypatch.setattr(config, "CRON_SECRET", "")
    assert client.get("/alerts/run", headers={"Authorization": "Bearer "}).status_code == 401


def test_settings_round_trip(db, monkeypatch):
    app.dependency_overrides[firebase.verify_firebase_token] = lambda: "u9"
    try:
        assert client.get("/alerts/settings").json() == {"email_enabled": False, "email": None, "days_before": [1, 3]}
        res = client.put("/alerts/settings", json={"email_enabled": True, "email": "me@example.com", "days_before": [7, 1, 1]})
        assert res.status_code == 200
        assert res.json()["days_before"] == [1, 7]
        assert client.get("/alerts/settings").json()["email"] == "me@example.com"
        assert client.put("/alerts/settings", json={"email_enabled": True}).status_code == 400
        assert client.put("/alerts/settings", json={"email": "not-an-email"}).status_code == 422
    finally:
        app.dependency_overrides.clear()
