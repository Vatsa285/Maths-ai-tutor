"""Use OpenAI's structured Responses interface with ephemeral image inputs."""

from base64 import b64encode
from openai import AsyncOpenAI


async def request(key, model, system, user, images, schema, temperature):
    parts = [{"type": "input_text", "text": user}]
    for data in images:
        uri = "data:image/jpeg;base64," + b64encode(data).decode()
        parts.append({"type": "input_image", "image_url": uri, "detail": "auto"})
    async with AsyncOpenAI(api_key=key, max_retries=0) as client:
        reply = await client.responses.parse(
            model=model,
            instructions=system,
            store=False,
            input=[{"role": "user", "content": parts}],
            text_format=schema,
            temperature=temperature,
            max_output_tokens=8192,
        )
        return reply.output_text, getattr(reply.usage, "total_tokens", None)
