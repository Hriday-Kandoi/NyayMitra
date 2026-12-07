"""Guards for the Vercel backend deploy config."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _requirements() -> set[str]:
    lines = (ROOT / "backend" / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


def test_pyproject_dependencies_match_requirements():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert set(project["project"]["dependencies"]) == _requirements()


def test_vercel_entrypoint_is_the_app():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    module, attr = project["tool"]["vercel"]["entrypoint"].split(":")
    imported = __import__(module, fromlist=[attr])
    assert getattr(imported, attr).title == "NyayMitra API"


def test_cors_allows_configured_origin():
    from fastapi.testclient import TestClient

    from backend.main import app

    res = TestClient(app).options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert res.headers.get("access-control-allow-origin") == "http://localhost:3000"
