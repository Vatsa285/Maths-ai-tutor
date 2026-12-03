"""Run each maths fixture through the independent reference and diagnosis pipeline."""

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
