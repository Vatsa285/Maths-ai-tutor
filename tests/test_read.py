"""Check image boundaries and literal transcription against independent reading fixtures."""

from io import BytesIO
import json
from PIL import Image, ImageDraw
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


@pytest.mark.parametrize("box", [[250, 80, 300, 490], [0.25, 0.08, 0.30, 0.49]])
def test_live_vision_coordinates_keep_the_page_and_axis_order(box):
    from app.llm.gemini import GeminiRead

    wire = GeminiRead.model_validate(
        {
            "is_maths": True,
            "legible": True,
            "question_regions": [],
            "steps": [
                {"id": 1, "text": "2x = 8", "image_index": 1, "box_2d": box},
                {"id": 2, "text": "x = 4", "image_index": 1, "box_2d": [300, 80, 1200, 490]},
            ],
        }
    )
    read = tidy(ReadResult.model_validate_json(wire.model_dump_json()), 2)
    assert read.steps[0].image_index == 1 and read.steps[0].bbox == [0.08, 0.25, 0.49, 0.30]
    assert read.steps[1].bbox is None


async def test_finds_the_first_error_location_when_original_boxes_are_missing():
    from app.pipeline.read import locate_mistake
    from app.schemas import Diagnosis, PageRegion
    from app.session import Session

    class Locate:
        mode = "live"

        async def generate_json(self, **kwargs):
            assert kwargs["stage"] == "locate_mistake"
            assert kwargs["images"] == [b"page two"]
            assert json.loads(kwargs["user"]) == {
                "previous": None,
                "target": "x = 6",
                "following": None,
            }
            return PageRegion(image_index=1, bbox=[0.1, 0.2, 0.4, 0.3])

    session = Session(
        images=[b"page one", b"page two"],
        llm=Locate(),
        read=ReadResult(
            is_maths=True,
            legible=True,
            steps=[Step(id=1, text="3x = 9"), Step(id=2, text="x = 6", image_index=1)],
        ),
        diagnosis=Diagnosis(verdict="incorrect", first_error_step=2),
    )
    await locate_mistake(session)
    assert session.read.steps[0].bbox is None
    assert session.read.steps[1].image_index == 1 and session.read.steps[1].bbox == [0.1, 0.2, 0.4, 0.3]


async def test_multipage_keeps_server_page_indices_and_rotates_only_the_sideways_photo():
    from app.imaging import rotate

    front = (ROOT / "samples" / "linear.jpg").read_bytes()
    sideways = rotate(front, 90)
    upright_second = rotate(sideways, 270)

    class Vision:
        mode = "live"

        async def generate_json(self, **kwargs):
            assert len(kwargs["images"]) == 1
            photo = kwargs["images"][0]
            if photo == sideways:
                return ReadResult(is_maths=True, legible=False, rotation_needed=270)
            return ReadResult(
                is_maths=True,
                legible=True,
                question_text="Solve 3x = 9." if photo == front else None,
                steps=[
                    Step(
                        id=1,
                        text="3x = 9" if photo == front else "x = 6",
                        image_index=7,
                        bbox=[0.1, 0.2, 0.4, 0.26],
                    )
                ],
            )

    photos = [front, sideways]
    result = await read_notebook(Vision(), photos)
    assert photos == [front, upright_second]
    assert [(s.id, s.image_index, s.text) for s in result.steps] == [(1, 0, "3x = 9"), (2, 1, "x = 6")]
    assert all(step.bbox for step in result.steps)

    first = await read_notebook(Vision(), [front])
    assert first.steps[0].image_index == 0 and first.steps[0].bbox


def test_distinct_columns_keep_the_later_column_box():
    read = ReadResult(
        is_maths=True,
        legible=True,
        steps=[
            Step(id=1, text="2x = 8", bbox=[0.1, 0.65, 0.31, 0.72]),
            Step(id=2, text="x = 6", bbox=[0.56, 0.16, 0.81, 0.23]),
        ],
    )
    assert tidy(read, 1).steps[1].bbox == [0.56, 0.16, 0.81, 0.23]


def test_missing_box_recovery_uses_exactly_one_visible_row():
    from app.imaging import infer_line_box, jpeg

    page = Image.new("RGB", (540, 600), "white")
    draw = ImageDraw.Draw(page)
    for x in range(76, 180, 12):
        draw.rectangle((x, 175, x + 6, 185), fill="black")
    before, after = [0.12, 0.22, 0.38, 0.27], [0.12, 0.36, 0.38, 0.40]
    box = infer_line_box(jpeg(page), before, after)
    assert box and box[1] < 180 / 600 < box[3]
    for x in range(76, 180, 12):
        draw.rectangle((x, 200, x + 6, 210), fill="black")
    assert infer_line_box(jpeg(page), before, after) is None


def test_exif():
    image = Image.new("RGB", (800, 410))
    exif = Image.Exif()
    exif[274] = 6
    buf = BytesIO()
    image.save(buf, "JPEG", exif=exif)
    out, _ = prepare(buf.getvalue())
    image = Image.open(BytesIO(out))
    assert image.size == (410, 800) and not image.getexif()
