"""An opt-in real vision call checks provider configuration without submitting student data."""

import pytest
from app.config import ROOT, settings
from app.imaging import prepare
from app.llm.base import Client
from app.pipeline.read import read_notebook


@pytest.mark.live
async def test_vision_smoke():
    if not settings.key or settings.llm_mode == "replay":
        pytest.skip("A live provider key and model IDs are required")
    page, _ = prepare((ROOT / "samples/quadratic.jpg").read_bytes())
    result = await read_notebook(Client(), [page])
    assert result.is_maths and result.legible and result.question_text and result.steps
