"""Render reproducible test notebook pages and build exact-key synthetic READ fixtures."""

import json
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
from app.config import ROOT
from app.imaging import prepare
from app.llm.cache import Cache, cache_key
from app.pipeline import prompt
from app.schemas import ReadResult, Step


def render(path):
    g = json.loads(path.read_text("utf-8"))
    name = path.name.split(".")[0]
    w, h = 960, 620
    page = Image.new("RGB", (w, h), (250, 248, 238))
    draw = ImageDraw.Draw(page)
    for y in range(74, h, 48):
        draw.line((0, y, w, y), fill="#c8d5db", width=2)
    draw.line((64, 0, 64, h), fill="#deb6ac", width=2)
    font = ImageFont.truetype(str(ROOT / "static/fonts/Kalam-Regular.ttf"), 31)
    y = 25
    for line in textwrap.wrap(g["question"], width=54):
        draw.text((84, y), line, font=font, fill="#29374b")
        y += 48
    y += 48
    steps = []
    for i, line in enumerate(g["steps"], 1):
        x = 86 + (i % 3) * 4
        draw.text((x, y), line, font=font, fill="#304d74")
        bounds = draw.textbbox((x, y), line, font=font)
        steps.append(
            Step(
                id=i,
                text=line,
                bbox=[
                    max(0, (bounds[0] - 8) / w),
                    max(0, (bounds[1] - 8) / h),
                    min(1, (bounds[2] + 8) / w),
                    min(1, (bounds[3] + 8) / h),
                ],
            )
        )
        y += 55
    page = page.rotate(0.28, resample=Image.Resampling.BICUBIC, fillcolor=(247, 245, 232))
    rng = np.random.default_rng(219)
    pixels = (
        np.asarray(page).astype(float)
        + rng.normal(0, 0.85, (h, w, 1))
        - np.linspace(7, 0, w)[None, :, None]
    )
    page = Image.fromarray(np.clip(pixels, 0, 255).astype("uint8"))
    if name == "dark":
        page = page.filter(ImageFilter.GaussianBlur(9)).point(lambda p: int(p * 0.12))
    jpg = path.with_name(name + ".jpg")
    page.save(jpg, quality=81, optimize=True)
    assert jpg.stat().st_size < 300000
    images = [prepare(jpg.read_bytes())[0]]
    read = ReadResult(
        is_maths=g["maths"],
        legible=g["legible"],
        question_text=g["question"] or None,
        steps=steps,
        issues=["dark", "blurry"] if name == "dark" else [],
        language="hi" if name == "hindi" else "en",
    )
    key = cache_key(
        "read", "vision", prompt("read"), "Read the supplied pages in order.", images, ReadResult
    )
    Cache().write(key, read)


if __name__ == "__main__":
    for path in sorted((ROOT / "samples").glob("*.expected.json")):
        render(path)
    print("Rendered twelve synthetic notebook fixtures and their literal read responses.")
