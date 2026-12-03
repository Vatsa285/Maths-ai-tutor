"""Exercise public disclosure, restart, retry, anti-gaming and both demo journeys."""

import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import ROOT
from app.leak_guard import leaks, forbidden, lint
from app.policy import State, next_state, can_reveal
from app.schemas import Reference, Diagnosis, ReplyAnalysis
from app.session import Store, Session
from app.errors import Problem
from eval.personas import PERSONAS, journey, open_sample


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p[0])
def test_persona(persona):
    pack = json.loads((ROOT / "demo_cache/curated" / (persona[1] + ".json")).read_text("utf-8"))
    ref, d = Reference(**pack["reference"]), Diagnosis(**pack["diagnosis"])
    with TestClient(app) as client:
        turns = journey(client, persona)
    for turn in turns:
        assert not leaks(turn["message"], forbidden(ref, d, turn["level"]))
        assert not {"answers", "correct_step_text", "reference", "forbidden"} & turn.keys()


@pytest.mark.parametrize(
    "s", ["so x is 3", "x = ३.०", "जवाब है ३", r"answer = \frac{6}{2}", "therefore 1+2", "roots are 3"]
)
def test_leaks(s):
    assert leaks(s, ["3"])


def test_guard_context():
    assert leaks("The value equals sqrt(9). Try the next line?", ["3"])
    assert leaks("The roots are 8 or 3.", ["3"])
    assert not leaks("The example uses y = 3x + 8. Can you check the coefficient?", ["3"])
    assert not leaks("What does the coefficient 3 multiply?", ["3"])
    assert leaks("x = ½", ["0.5"])
    assert not lint("Obviously yes?", 1, "en")
    d = Diagnosis(verdict="incorrect", correct_step_text="x+8")
    ref = Reference(topic="Algebra", answer_type="numeric", answers=["19"], steps=[])
    assert leaks("Try x+8 here?", forbidden(ref, d, 5))
    assert not leaks("Try x+8 here?", forbidden(ref, d, 6))


@pytest.mark.parametrize(
    "category,level,action",
    [
        ("correct_fix", 2, "resolved"),
        ("partial_fix", 2, "partial"),
        ("same_mistake", 3, "hint"),
        ("new_mistake", 3, "hint"),
        ("confused", 3, "hint"),
        ("asks_for_answer", 3, "smaller"),
        ("denies_hypothesis", 2, "rediagnose"),
        ("explains_own_thinking", 2, "rediagnose"),
        ("off_topic", 2, "redirect"),
        ("emotional", 2, "empathy"),
        ("greeting", 2, "prompt"),
        ("other", 2, "prompt"),
    ],
)
def test_rules(category, level, action):
    s, a = next_state(State(phase="tutor", level=2), ReplyAnalysis(category=category))
    assert (s.level, a) == (level, action)


def test_other_rules():
    s = State(phase="tutor", level=4)
    assert next_state(s, None)[1] == "try_first"
    a = ReplyAnalysis(category="same_mistake")
    s, _ = next_state(s, a)
    assert s.level == 4 and next_state(s, None)[0].level == 5
    s = State(phase="tutor", level=6)
    assert not can_reveal(s, True)
    s, _ = next_state(s, a)
    assert can_reveal(s, True) and not can_reveal(s, False)
    assert next_state(State(total_attempts=39), a)[1] == "break"
    assert next_state(State(level=3, low_trust=True), ReplyAnalysis(category="confused"))[0].level == 3
    assert (
        next_state(State(consecutive_off=2), ReplyAnalysis(category="other", injection_suspected=True))[1]
        == "pause"
    )
    assert (
        next_state(State(consecutive_vague=1), ReplyAnalysis(category="other"), vague=True)[1] == "yes_no"
    )
    assert next_state(State(), ReplyAnalysis(category="correct_fix", reasoning_sound=False))[1] == "why"


def test_restore_idempotency_and_delete():
    with TestClient(app) as c:
        base, _ = open_sample(c, "expansion")
        req = {"turn_id": "repeat"}
        a = c.post(base + "/hint", json=req)
        assert a.json() == c.post(base + "/hint", json=req).json()
        assert c.post(base + "/reveal", json={"turn_id": "new", "confirm": True}).status_code == 409
        snapshot = c.get(base).json()
        assert len(snapshot["messages"]) == 2 and "correct_step_text" not in json.dumps(snapshot)
        assert c.delete(base).is_success and c.get(base).status_code == 404


def test_cap_ttl():
    store = Store(ttl=1, cap=1)
    s = store.add(Session())
    with pytest.raises(Problem):
        store.add(Session())
    s.touched -= 2
    with pytest.raises(Problem):
        store.get(s.id)
