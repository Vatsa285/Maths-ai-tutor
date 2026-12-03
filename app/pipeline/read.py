"""Preserve literal lines and discard coordinates that cannot support a fair annotation."""

from app.i18n import digits
from app.imaging import rotate
from app.pipeline import prompt
from app.schemas import ReadResult, Step


def tidy(read, image_count):
    last = {}
    kept = []
    for step in read.steps:
        if not step.text.strip():
            continue
        step.text = digits(step.text.strip())
        step.id = len(kept) + 1
        b = step.bbox
        valid = (
            b
            and len(b) == 4
            and all(0 <= v <= 1 for v in b)
            and b[2] > b[0]
            and b[3] > b[1]
            and (b[2] - b[0]) * (b[3] - b[1]) <= 0.6
        )
        if (
            not valid
            or not 0 <= step.image_index < image_count
            or b[1] < last.get(step.image_index, -1) - 0.08
        ):
            step.bbox = None
        else:
            last[step.image_index] = b[1]
        kept.append(step)
    read.steps = kept
    return read


async def read_notebook(llm, images, question="", attempt=""):
    if images:

        async def transcribe():
            return await llm.generate_json(
                stage="read",
                role="vision",
                system=prompt("read"),
                user="Read the supplied pages in order.",
                images=images,
                schema=ReadResult,
            )

        result = await transcribe()
        if result.rotation_needed:
            images[:] = [rotate(b, result.rotation_needed) for b in images]
            result = await transcribe()
    else:
        result = ReadResult(is_maths=True, legible=True, question_source="typed")
    if question.strip():
        result.question_text = question.strip()
        result.question_source = "typed"
    if attempt.strip():
        result.steps = [Step(id=i, text=s) for i, s in enumerate(attempt.splitlines(), 1) if s.strip()]
    return tidy(result, len(images))
