"""Test public failure envelopes, retry boundaries, cache isolation and low trust."""

from io import BytesIO
import asyncio
import httpx
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from google.genai.errors import ClientError
from app.config import Settings, settings
from app.errors import LLMOutputError, Problem
from app.imaging import prepare
from app.llm import gemini
from app.llm.base import Client
from app.llm.cache import Cache
from app.main import app
from app.schemas import Wording, ReadResult, Reference, Step, Diagnosis
from app.pipeline.diagnose import diagnose
from app.security import Buckets


def test_security_errors(monkeypatch):
    with TestClient(app) as c:
        r = c.get("/api/health")
        assert (
            r.headers["x-frame-options"] == "DENY"
            and "frame-ancestors" in r.headers["content-security-policy"]
        )
        assert c.post("/api/sessions", headers={"Origin": "https://example.org"}).status_code == 403
        r = c.post("/api/sessions/test/reply", json={"level": 7})
        assert r.status_code == 422 and "error" in r.json()
        assert c.get("/api/debug/anything").status_code == 404
        r = c.post("/api/sessions", files={"images": ("fake.jpg", b"bad")})
        assert r.status_code == 415
        assert c.post("/api/sessions", headers={"content-length": "90000000"}).status_code == 413
        assert c.get("/samples/quadratic.expected.json").status_code == 404
        monkeypatch.setattr(settings, "rate_limit_per_min", 1)
        from app.security import buckets

        buckets.entries.clear()
        c.post("/api/sessions")
        r = c.post("/api/sessions")
        assert r.status_code == 429 and r.headers["retry-after"]
    b = Buckets()
    assert b.allow("id", 1) and not b.allow("id", 1)


def test_heic_and_pixel_cap(monkeypatch):
    image = Image.new("RGB", (350, 450))
    buf = BytesIO()
    image.save(buf, "HEIF")
    assert prepare(buf.getvalue())[0].startswith(b"\xff\xd8")
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 200)
    with pytest.raises(Problem) as err:
        prepare(buf.getvalue())
    assert err.value.status == 413


def config(**kw):
    return Settings(
        _env_file=None,
        llm_mode="live",
        gemini_api_key="unit",
        vision_model="vision",
        reason_model="reason",
        fast_model="fast",
        llm_max_retries=0,
        **kw,
    )


async def generate(client, role="fast"):
    return await client.generate_json(
        stage="test", role=role, system="unit", user="synthetic", schema=Wording
    )


async def test_invalid_repair_and_fallback(monkeypatch):
    calls = []

    async def fake(key, model, system, user, *_):
        calls.append((model, user))
        if model == "reason":
            raise httpx.ConnectError("unavailable")
        if len(calls) == 2:
            return "{}", None
        return '{"message":"Ready?"}', 2

    monkeypatch.setattr(gemini, "request", fake)
    client = Client(config())
    assert (await generate(client, "reason")).message == "Ready?"
    assert client.degraded and calls[-1][1].startswith("synthetic\nRepair")

    async def invalid(*_):
        return "garbage", None

    monkeypatch.setattr(gemini, "request", invalid)
    with pytest.raises(LLMOutputError):
        await generate(Client(config()))


async def test_transient_timeout_retry_and_no_lifetime_provider_limit(monkeypatch):
    attempts = []

    async def fake(*_):
        attempts.append(1)
        if len(attempts) == 1:
            raise TimeoutError
        return '{"message":"Ready?"}', None

    monkeypatch.setattr(gemini, "request", fake)
    conf = config()
    conf.llm_max_retries = 1
    client = Client(conf)
    assert (await generate(client)).message == "Ready?" and client.calls == 2
    for _ in range(60):
        assert (await generate(client)).message == "Ready?"
    assert client.calls == 62


async def test_quota_cooldown_returns_without_retrying(monkeypatch):
    async def limited(*args):
        raise ClientError(
            429,
            {
                "error": {
                    "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "50s"}]
                }
            },
        )

    monkeypatch.setattr(gemini, "request", limited)
    conf = config()
    conf.llm_max_retries = 3
    client = Client(conf)
    with pytest.raises(Problem) as err:
        await asyncio.wait_for(generate(client), 1)
    assert err.value.error["code"] == "provider_quota" and client.calls == 1


async def test_retry_after_model_access_is_restored(monkeypatch):
    async def missing(*args):
        raise ClientError(404, {})

    async def restored(*args):
        return '{"message":"Ready?"}', 1

    monkeypatch.setattr(gemini, "request", missing)
    client = Client(config())
    with pytest.raises(Problem) as err:
        await generate(client, "vision")
    assert err.value.error["code"] == "provider_model" and "VISION_MODEL" in client.config.reason
    monkeypatch.setattr(gemini, "request", restored)
    assert (await generate(client, "vision")).message == "Ready?"
    assert not client.config.reason


async def test_cache_no_network_or_student_record(tmp_path, monkeypatch):
    async def fake(*_):
        return '{"message":"Ready?"}', None

    monkeypatch.setattr(gemini, "request", fake)
    conf = config()
    conf.llm_mode = "record"
    await generate(Client(conf, cache=Cache(tmp_path)))
    assert not list(tmp_path.iterdir())
    await generate(Client(conf, record_allowed=True, cache=Cache(tmp_path)))
    assert len(list(tmp_path.iterdir())) == 1

    async def deny(*_):
        raise AssertionError("network attempted")

    monkeypatch.setattr(gemini, "request", deny)
    assert (await generate(Client(conf, replay=True, cache=Cache(tmp_path)))).message == "Ready?"
    with pytest.raises(Problem, match="offline"):
        await generate(Client(conf, replay=True, cache=Cache(tmp_path)), "vision")


async def test_glyph_low_trust_and_id_repair():
    class Mock:
        degraded = False

        def __init__(self):
            self.count = 0

        async def generate_json(self, **kw):
            self.count += 1
            return Diagnosis(verdict="incorrect", first_error_step=42 if self.count == 1 else 1)

    read = ReadResult(is_maths=True, legible=True, steps=[Step(id=1, text="x", confidence=0.4)])
    ref = Reference(topic="Algebra", answer_type="expression", steps=[], answers=["x"], verified="sympy")
    llm = Mock()
    d = await diagnose(llm, read, ref, "en")
    assert d.verdict == "unclear" and d.first_error_step is None and llm.count == 2


async def test_session_lock_serialises():
    from app.routes import transaction
    from app.session import Session, store

    s = store.add(Session())

    async def change():
        async with transaction(s.id) as work:
            await asyncio.sleep(0.01)
            work.state.help_used += 1

    await asyncio.gather(change(), change())
    assert s.state.help_used == 2
