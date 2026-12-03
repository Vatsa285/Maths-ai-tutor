"""Use Claude's JSON output format with a schema transformed for its API."""

from base64 import b64encode
from anthropic import AsyncAnthropic, transform_schema


async def request(key, model, system, user, images, schema, temperature):
    parts = [
        {
            "type": "image",
            "source": {"type": "base64", "media_type": "image/jpeg", "data": b64encode(b).decode()},
        }
        for b in images
    ]
    parts.append({"type": "text", "text": user})
    async with AsyncAnthropic(api_key=key, max_retries=0) as client:
        reply = await client.messages.create(
            model=model,
            system=system,
            messages=[{"role": "user", "content": parts}],
            max_tokens=8192,
            temperature=temperature,
            output_config={"format": {"type": "json_schema", "schema": transform_schema(schema)}},
        )
        return next((b.text for b in reply.content if b.type == "text"), ""), reply.usage.output_tokens
