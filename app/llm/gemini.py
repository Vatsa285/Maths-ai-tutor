"""Send literal JPEGs and a JSON schema through the Gemini SDK."""

from typing import Annotated
from pydantic import AfterValidator, Field
from google import genai
from google.genai import types
from app.schemas import PageRegion, ReadResult, Step


def normalized_box(coords):
    if not coords or len(coords) != 4 or not all(0 <= v <= 1000 for v in coords):
        return None
    scale = 1 if max(coords) <= 1 and any(0 < value < 1 for value in coords) else 1000
    top, left, bottom, right = coords
    return [left / scale, top / scale, right / scale, bottom / scale]


GeminiBox = Annotated[
    list[float] | None,
    Field(
        alias="box_2d",
        description="Ink bounds [ymin, xmin, ymax, xmax], relative to this whole image on a 0–1000 scale. Use null if unlocatable.",
    ),
    AfterValidator(normalized_box),
]


class GeminiStep(Step):
    image_index: int
    bbox: GeminiBox


class GeminiRegion(PageRegion):
    bbox: GeminiBox


class GeminiRead(ReadResult):
    steps: list[GeminiStep] = Field(max_length=100)
    question_regions: list[GeminiRegion]


def generation_schema(model):
    """Keep the output shape on Gemini and enforce length and numeric limits in Pydantic."""
    schema = model.model_json_schema()

    def simplify(node):
        for key in ("maxLength", "maxItems", "minimum", "maximum", "default", "title"):
            node.pop(key, None)
        for key in ("properties", "$defs"):
            for child in node.get(key, {}).values():
                simplify(child)
        if "items" in node:
            simplify(node["items"])
        for child in node.get("anyOf", []):
            simplify(child)

    simplify(schema)
    return schema


async def request(key, model, system, user, images, schema, temperature):
    wire_schema = {ReadResult: GeminiRead, PageRegion: GeminiRegion}.get(schema, schema)
    if wire_schema is GeminiRead:
        system += (
            "\nFor the Gemini response, supply box_2d in the coordinate system specified by the schema. "
            "The server converts these boxes to xyxy. Locate the printed or written question separately "
            "from each visible work line. Count full images from zero, including their margins. "
            "Use the literal Unicode ± for the plus-or-minus sign. Do not use nonprinting control codes."
        )
    if wire_schema is GeminiRegion:
        system += "\nUse box_2d in [ymin, xmin, ymax, xmax] order on a 0–1000 scale."
    parts = [types.Part.from_text(text=user)]
    parts.extend(types.Part.from_bytes(data=b, mime_type="image/jpeg") for b in images)
    async with genai.Client(api_key=key).aio as client:
        reply = await client.models.generate_content(
            model=model,
            contents=parts,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=temperature,
                response_mime_type="application/json",
                response_json_schema=generation_schema(wire_schema),
                max_output_tokens=8192,
            ),
        )
        raw = reply.text
        if wire_schema is not schema:
            raw = wire_schema.model_validate_json(raw or "").model_dump_json(by_alias=False)
        return raw, getattr(reply.usage_metadata, "total_token_count", None)
