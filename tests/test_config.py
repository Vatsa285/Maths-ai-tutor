"""Exercise both launch modes and the credential-independent health check."""

from fastapi.testclient import TestClient
from app.main import app
from app.config import Settings


def test_startup():
    client = TestClient(app)
    assert client.get("/api/health").json() == {"ok": True}
    assert client.get("/api/config").json()["languages"] == ["en", "hi", "hinglish"]
    assert Settings(_env_file=None, llm_mode="live", gemini_api_key="").reason
    assert not Settings(_env_file=None, llm_mode="replay").reason
