"""Check image boundaries and literal transcription against independent reading fixtures."""

from io import BytesIO
import json
from PIL import Image
import pytest
from app.config import ROOT
from app.errors import Problem
from app.imaging import prepare
from app.llm.base import Client
from app.pipeline.read import read_notebook, tidy
from app.schemas import Step, ReadResult


@pytest.mark.parametrize("name", [p.stem for p in (ROOT / "samples").glob("*.jpg")])
async def test_fixture(name):
    gold = json.loads((ROOT / "samples" / (name + ".expected.json")).read_text("utf-8"))
    data, flags = prepare((ROOT / "samples" / (name + ".jpg")).read_bytes())
    read = await read_notebook(Client(replay=True), [data])
    assert [s.text for s in read.steps] == gold["steps"]
    assert read.is_maths == gold["maths"]
    if name == "dark":
        assert {"dark", "blurry"} <= set(flags)


def test_corrupt_tiny_large():
    for data in [b"<svg>", "%PDF".encode(), b"bad"]:
        with pytest.raises(Problem):
            prepare(data)
    buf = BytesIO()
    Image.new("RGB", (100, 360)).save(buf, "PNG")
    with pytest.raises(Problem, match="closer"):
        prepare(buf.getvalue())
    with pytest.raises(Problem, match="smaller"):
        prepare(b"large", max_mb=0)


def test_bad_boxes():
    read = ReadResult(is_maths=True, legible=True, steps=[Step(id=42, text="x = -२", bbox=[0, 0, 1, 1])])
    result = tidy(read, 1).steps[0]
    assert (result.id, result.text, result.bbox) == (1, "x = -2", None)


def test_exif():
    image = Image.new("RGB", (800, 410))
    exif = Image.Exif()
    exif[274] = 6
    buf = BytesIO()
    image.save(buf, "JPEG", exif=exif)
    out, _ = prepare(buf.getvalue())
    image = Image.open(BytesIO(out))
    assert image.size == (410, 800) and not image.getexif()
