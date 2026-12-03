"""An opt-in real vision call checks provider configuration without submitting student data."""

from io import BytesIO
from PIL import Image, ImageDraw
import pytest
from pydantic import BaseModel
from app.config import settings
from app.llm.base import Client


class Smoke(BaseModel):
    text: str


@pytest.mark.live
async def test_vision_smoke():
    if not settings.key or settings.llm_mode == "replay":
        pytest.skip("A live provider key and model IDs are required")
    page = Image.new("RGB", (360, 320), "white")
    ImageDraw.Draw(page).text((25, 80), "2 + 2", fill="black", font_size=60)
    buf = BytesIO()
    page.save(buf, "JPEG")
    result = await Client().generate_json(
        role="vision",
        stage="smoke",
        system="Transcribe exactly.",
        user="Read the image.",
        schema=Smoke,
        images=[buf.getvalue()],
    )
    assert "2" in result.text
