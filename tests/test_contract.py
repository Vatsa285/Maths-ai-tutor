"""Verify public routes with typed work, multiple pages, language selection and disclosure gates."""

import asyncio
import json
from fastapi.testclient import TestClient
import pytest
from app.config import ROOT, settings
from app.main import app
from app.leak_guard import leaks
from app.schemas import Wording, Diagnosis, Reference
from app.session import Session, store
from app.policy import State
from app.pipeline.turn import word
from eval.personas import events, open_sample, send


def test_typed_read_and_review():
    with TestClient(app) as c:
        r = c.post(
            "/api/sessions",
            data={"typed_question": "Compute a sum", "typed_steps": "8 + 1 = 10", "language": "hi"},
        )
        base = "/api/sessions/" + r.json()["session_id"]
        result = events(c.post(base + "/read"))
        assert result["steps"][0]["text"] == "8 + 1 = 10"
        assert c.get(base).json()["language"] == "hi"
        miss = c.post(
            base + "/confirm", json={"question": "A fresh unrecorded question", "steps": result["steps"]}
        )
        assert "cache_miss" in miss.text and c.get(base).json()["phase"] == "confirm"


@pytest.mark.parametrize("count", [1, 2, 3])
def test_photo_count(count):
    data = (ROOT / "samples/quadratic.jpg").read_bytes()
    with TestClient(app) as c:
        r = c.post("/api/sessions", files=[("images", ("page.jpg", data, "image/jpeg"))] * count)
        assert r.is_success
        base = "/api/sessions/" + r.json()["session_id"]
        public = c.get(base).json()
        assert (
            len(public["images"]) == count
            and c.get(public["images"][-1]).headers["content-type"] == "image/jpeg"
        )


def test_read_deadline_preserves_uploaded_photo_for_retry(monkeypatch):
    from app import routes
    from app.schemas import ReadResult

    async def stalled(*_):
        await asyncio.sleep(10)

    async def recovered(*_):
        return ReadResult(is_maths=True, legible=True)

    monkeypatch.setattr(settings, "llm_timeout_s", 1)
    monkeypatch.setattr(routes, "read_notebook", stalled)
    with TestClient(app) as c:
        photo = (ROOT / "samples/quadratic.jpg").read_bytes()
        session = c.post("/api/sessions", files={"images": ("page.jpg", photo, "image/jpeg")}).json()
        base = "/api/sessions/" + session["session_id"]
        assert "provider_timeout" in c.post(base + "/read").text
        assert c.get(base).json()["phase"] == "read" and c.get(base + "/images/0").is_success
        monkeypatch.setattr(routes, "read_notebook", recovered)
        assert events(c.post(base + "/read"))["legible"]
        assert c.get(base).json()["phase"] == "confirm"


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
def test_language_opening(language):
    with TestClient(app) as c:
        _, result = open_sample(c, "expansion", language)
        text = result["turn"]["message"]
        assert {"en": "Did", "hi": "क्या", "hinglish": "Kya"}[language] in text


def test_full_session_redaction_and_deliberate_reveal(monkeypatch):
    monkeypatch.setattr(settings, "debug_panel", True)
    with TestClient(app) as c:
        base, opening = open_sample(c, "expansion")
        forbidden = "x^2 + 4x + 4"
        assert forbidden not in json.dumps(opening)

        def snapshot():
            views = [c.get(base).json(), c.get("/api/debug/" + base.rsplit("/", 1)[1]).json()]
            assert "correct_step_text" not in json.dumps(views)
            return json.dumps(views, ensure_ascii=False)

        assert forbidden not in snapshot()
        for i in range(4):
            current = send(c, base, "I am stuck")
            if current["level"] < 6:
                assert forbidden not in snapshot()
        assert current["level"] == 6
        assert c.post(base + "/reveal", json={"turn_id": "early", "confirm": True}).status_code == 409
        assert send(c, base, "x + 91")["can_reveal"]
        assert c.post(base + "/reveal", json={"turn_id": "declined", "confirm": False}).status_code == 409
        result = c.post(base + "/reveal", json={"turn_id": "allowed", "confirm": True}).json()
        assert result["level"] == 7 and "x = 2" in result["message"]
        assert result["phase"] == "redo" and c.post(base + "/twin").status_code == 409
        assert send(c, base, "2")["phase"] == "practice"
        assert c.post(base + "/twin").is_success


async def test_bad_wording_is_regenerated_then_replaced():
    class UnsafeWord:
        mode = "live"
        exact_dialogue = False
        calls = 0

        async def generate_json(self, **kw):
            self.calls += 1
            return Wording(message="The answer is 13. Can you see why?")

    s = Session(llm=UnsafeWord(), state=State(phase="tutor", level=1))
    from app.schemas import ReadResult

    s.read = ReadResult(is_maths=True, legible=True)
    s.diagnosis = Diagnosis(verdict="incorrect", correct_step_text="x+18")
    s.reference = Reference(topic="Algebra", steps=[], answers=["13"], answer_type="numeric")
    msg = await word(s, "hint")
    assert s.llm.calls == 2 and len(s.events) == 2 and not leaks(msg, ["13", "x+18"])


def test_transaction_rolls_back_after_miss():
    with TestClient(app) as c:
        base, _ = open_sample(c, "expansion")
        s = store.get(base.split("/")[-1])
        s.llm.exact_dialogue = True
        r = c.post(base + "/reply", json={"turn_id": "unrecorded", "text": "new wording"})
        assert r.status_code == 409 and len(c.get(base).json()["messages"]) == 1
