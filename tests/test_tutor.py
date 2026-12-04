"""Exercise public disclosure, restart, retry, anti-gaming and both demo journeys."""

import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import ROOT
from app.leak_guard import leaks, forbidden, lint
from app.policy import State, next_state, can_reveal
from app.schemas import Reference, Diagnosis, ReplyAnalysis, Twin
from app.verify import check_spec
from app.session import Store, Session
from app.errors import Problem
from eval.personas import PERSONAS, journey, open_sample, send


@pytest.mark.parametrize("path", sorted((ROOT / "demo_cache/curated").glob("*.json")), ids=lambda p: p.stem)
def test_sample_practice_problems_are_distinct_and_verified(path):
    pack = json.loads(path.read_text("utf-8"))
    first, second = [Twin.model_validate(pack[key]) for key in ("twin", "second_twin")]
    assert first.problem != second.problem and first.answers != second.answers
    assert check_spec(first.check, first.answers) and check_spec(second.check, second.answers)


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


def test_tutor_continues_after_repeated_questions():
    from app.security import buckets

    with TestClient(app) as c:
        base, _ = open_sample(c, "quadratic")
        for _ in range(43):
            buckets.entries.clear()
            assert send(c, base, "I don't understand")["phase"] == "tutor"
        snapshot = c.get(base).json()
        assert sum(m["role"] == "tutor" for m in snapshot["messages"]) == 44
        assert snapshot["twins_solved"] == 0 and snapshot["diagnosis"]["first_error_step"] == 3


def test_two_correct_twin_answers_required_and_doubts_remain_available():
    from app.security import buckets

    with TestClient(app) as c:
        base, opening = open_sample(c, "linear")
        assert opening["turn"]["phase"] == "practice" and not c.get(base).json()["mastered"]
        assert send(c, base, "Why do we subtract from both sides?")["action"] == "doubt"
        assert c.get(base).json()["action"] == "correct"
        first = c.post(base + "/twin").json()["problem"]
        for _ in range(43):
            buckets.entries.clear()
            still_trying = send(c, base, "9", "twin/answer")
            assert still_trying["twins_solved"] == 0 and still_trying["phase"] == "twin"
        reply = {"turn_id": "round-one", "text": "5", "twin_round": 1}
        accepted = c.post(base + "/twin/answer", json=reply).json()
        assert accepted["phase"] == "practice" and accepted["twins_solved"] == 1
        assert not c.get(base).json()["mastered"]
        second = c.post(base + "/twin").json()["problem"]
        assert second != first
        assert c.post(base + "/twin/answer", json=reply).json() == accepted
        assert (
            c.post(
                base + "/twin/answer", json={"turn_id": "stale", "text": "6", "twin_round": 1}
            ).status_code
            == 409
        )
        assert send(c, base, "5", "twin/answer")["twins_solved"] == 1
        complete = send(c, base, "6", "twin/answer")
        assert complete["phase"] == "done" and complete["twins_solved"] == 2
        assert "feel free to ask" in complete["message"]
        assert c.get(base).json()["mastered"] and c.post(base + "/twin").status_code == 409
        doubt = send(c, base, "Why do we do the same operation on both sides?")
        assert doubt["action"] == "doubt" and "preserves equality" in doubt["message"]


def test_cap_ttl():
    store = Store(ttl=1, cap=1)
    s = store.add(Session())
    with pytest.raises(Problem):
        store.add(Session())
    s.touched -= 2
    with pytest.raises(Problem):
        store.get(s.id)


def test_original_photo_focus_advances_and_clears_only_after_actual_corrections():
    from app.schemas import Check, ReadResult, Step
    from app.session import store

    s = store.add(Session(state=State(phase="tutor", level=1)))
    s.read = ReadResult(
        is_maths=True,
        legible=True,
        question_text="Solve 2x + 3 = 11.",
        steps=[
            Step(id=i, text=text, bbox=[0.1, i / 10, 0.5, i / 10 + 0.04])
            for i, text in enumerate(["2x + 3 = 11", "2x = 14", "x = 12", "x = 12"], 1)
        ],
    )
    s.reference = Reference(
        verified="sympy",
        topic="linear",
        answers=["4"],
        answer_type="numeric",
        steps=[],
        check=Check(kind="equation", lhs="2*x + 3", rhs="11"),
    )
    s.diagnosis = Diagnosis(verdict="incorrect", first_error_step=2, correct_step_text="2x = 8")
    base = "/api/sessions/" + s.id
    with TestClient(app) as c:

        def reply(turn_id, text):
            response = c.post(base + "/reply", json={"turn_id": turn_id, "text": text})
            assert response.is_success
            return response.json()

        original = c.get(base).json()["read"]
        assert reply("vague", "got it")["highlighted_step"] == 2
        second = reply("first", "2x = 8")
        assert second["highlighted_step"] == 3 and reply("first", "2x = 8") == second
        restored = c.get(base).json()
        assert restored["read"] == original and restored["diagnosis"]["first_error_step"] == 3
        final = reply("second", "x = 4")
        assert final["highlighted_step"] is None and final["phase"] == "practice"
        assert c.get(base).json()["diagnosis"]["first_error_step"] is None


@pytest.mark.parametrize("quoted_old_line", [False, True])
async def test_math_in_explanation_checked_against_actual_reply(quoted_old_line):
    from app.pipeline.turn import assess
    from app.schemas import ReadResult, ReasonCheck, Step

    class Partial:
        mode = "live"

        async def generate_json(self, **kwargs):
            if kwargs["stage"] == "verify_explanation":
                request = json.loads(kwargs["user"])
                assert request["verified_equation"] == "2x = 8"
                return ReasonCheck(consistent="subtract 3" in request["learner_statement"])
            if quoted_old_line:
                return ReplyAnalysis(
                    category="new_mistake", extracted_expression="2x = 14", reasoning_sound=False
                )
            return ReplyAnalysis(category="explains_own_thinking")

    s = Session(llm=Partial())
    s.read = ReadResult(is_maths=True, legible=True, steps=[Step(id=1, text="2x = 14")])
    s.diagnosis = Diagnosis(verdict="incorrect", first_error_step=1, correct_step_text="2*x = 8")
    analysis = await assess(s, "I subtract 3 from both sides, so 2x = 8.")
    assert analysis.category == "correct_fix" and analysis.resolves_step
    assert not (await assess(s, "I subtract 3 from both sides, so 2x = 10.")).resolves_step


async def test_second_twin_stays_available_when_provider_quota_is_hit():
    from app.pipeline.twin import make_twin
    from app.schemas import Check, ReadResult

    class Quota:
        async def generate_json(self, **kwargs):
            raise Problem("provider_quota", "Quota limit", 429)

    check = Check(kind="equation", lhs="2x + 3", rhs="11")
    s = Session(
        llm=Quota(),
        state=State(phase="practice"),
        twins=1,
        twins_solved=1,
        read=ReadResult(is_maths=True, legible=True, question_text="Solve 4x + 2 = 14."),
        diagnosis=Diagnosis(verdict="correct"),
        reference=Reference(
            topic="Linear",
            answers=["3"],
            verified="sympy",
            answer_type="numeric",
            steps=[],
            check=Check(kind="equation", lhs="4x + 2", rhs="14"),
        ),
        twin=Twin(problem="Solve 2x + 3 = 11.", check=check, answers=["4"]),
    )
    question = await make_twin(s)
    assert question != "Solve 2x + 3 = 11."
    assert s.twin.answers == ["6"] and check_spec(s.twin.check, s.twin.answers)
    assert s.twins_solved == 1 and s.state.phase == "twin" and not s.mastered
