"""Send literal JPEGs and a JSON schema through the Gemini SDK."""

from google import genai
from google.genai import types


async def request(key, model, system, user, images, schema, temperature):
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
                response_json_schema=schema.model_json_schema(),
                max_output_tokens=8192,
            ),
        )
        return reply.text, getattr(reply.usage_metadata, "total_token_count", None)
