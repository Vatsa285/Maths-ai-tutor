"""Run each maths fixture through the independent reference and diagnosis pipeline."""

import asyncio
import json
import pytest
from app.config import ROOT
from app.imaging import prepare
from app.llm.base import Client
from app.pipeline.read import read_notebook
from app.pipeline.solve import solve
from app.pipeline.diagnose import diagnose, valid
from app.schemas import Diagnosis


@pytest.mark.parametrize("path", sorted((ROOT / "demo_cache/curated").glob("*.json")), ids=lambda p: p.stem)
async def test_diagnosis(path):
    gold = json.loads((ROOT / "samples" / (path.stem + ".expected.json")).read_text("utf-8"))
    client = Client(replay=True)
    read = await read_notebook(client, [prepare((ROOT / "samples" / (path.stem + ".jpg")).read_bytes())[0]])
    ref = await solve(client, read.question_text)
    assert ref.verified == "sympy"
    diag = await diagnose(client, read, ref, "en")
    assert (diag.verdict, diag.first_error_step, diag.error_class) == (
        gold["verdict"],
        gold["first_error_step"],
        gold["error_class"],
    )


def test_hallucinated_ids():
    assert not valid(Diagnosis(verdict="incorrect", first_error_step=42), {1, 2})
    assert not valid(Diagnosis(verdict="correct", first_error_step=1), {1, 2})


async def test_verified_equation_break_overrules_wrong_model_line():
    from app.schemas import Check, ReadResult, Reference, Step

    class WrongLine:
        mode = "live"
        degraded = False

        async def generate_json(self, **kwargs):
            return Diagnosis(verdict="incorrect", first_error_step=3)

    read = ReadResult(
        is_maths=True,
        legible=True,
        steps=[Step(id=i, text=text) for i, text in enumerate(["2x + 3 = 11", "2x = 14", "x = 12"], 1)],
    )
    ref = Reference(
        verified="sympy",
        answers=["4"],
        answer_type="numeric",
        topic="linear",
        steps=[],
        check=Check(kind="equation", lhs="2*x+3", rhs="11"),
    )
    d = await diagnose(WrongLine(), read, ref, "en")
    assert d.first_error_step == 2 and d.correct_step_text == "2x = 8"


@pytest.mark.parametrize("plus_or_minus", ["+-", "±", "\x11"])
async def test_uploaded_quadratic_is_marked_even_if_provider_returns_unclear(plus_or_minus):
    from app.schemas import ReadResult, Reference, Step
    from app.pipeline.read import tidy

    class Unclear:
        mode = "live"
        degraded = False

        async def generate_json(self, **_):
            return Diagnosis(verdict="unclear", confidence=0.5)

    read = ReadResult(
        is_maths=True,
        legible=True,
        question_text="Solve 2x² − 7x + 3 = 0 by the quadratic formula.",
        steps=[
            Step(id=i, text=line)
            for i, line in enumerate(
                [
                    "a = 2, b = -7, c = 3",
                    "D = 49 - 24 = 25",
                    f"x = (-7 {plus_or_minus} 5)/4",
                    "x = -1/2 or -3",
                ],
                1,
            )
        ],
    )
    ref = Reference(
        topic="quadratic", answer_type="roots", answers=["-3", "-1/2"], steps=[], verified="disagree"
    )
    result = await diagnose(Unclear(), tidy(read, 1), ref, "en")
    assert result.verdict == "incorrect" and result.first_error_step == 3
    assert result.correct_step_text == f"x = (+7 {'±' if plus_or_minus == chr(17) else plus_or_minus} 5)/4"


async def test_correct_incomplete_quadratic_does_not_mark_one_valid_root_as_wrong():
    from app.pipeline.diagnose import local_evidence
    from app.schemas import Reference, Step

    question = "Solve x² - 5x + 6 = 0."
    ref = Reference(topic="quadratic", answer_type="roots", answers=["2", "3"], steps=[], verified="sympy")
    steps = [Step(id=1, text="x^2 - 5x + 6 = 0"), Step(id=2, text="x = 2")]
    sound, mark = await asyncio.to_thread(local_evidence, steps, ref, {1, 2}, question)
    assert sound == {1} and mark is None
