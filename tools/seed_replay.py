"""Compile explicitly hand-authored demo responses for exact inputs; never claim a live recording."""

import asyncio
import json
from app.config import ROOT
from app.imaging import prepare
from app.llm.base import Client
from app.llm.cache import Cache, cache_key
from app.pipeline.read import read_notebook
from app.pipeline.solve import solve
from app.pipeline.diagnose import diagnose


class FixtureWriter:
    degraded = False

    def __init__(self, pack):
        self.pack = pack

    async def generate_json(self, *, role, stage, system, user, schema, images=(), temperature=0):
        data = self.pack[{"solve": "reference", "diagnose": "diagnosis", "twin": "twin"}[stage]]
        result = schema.model_validate(data)
        Cache().write(cache_key(stage, role, system, user, images, schema), result)
        return result


async def seed():
    for path in sorted((ROOT / "demo_cache/curated").glob("*.json")):
        client = FixtureWriter(json.loads(path.read_text("utf-8")))
        image = prepare((ROOT / "samples" / (path.stem + ".jpg")).read_bytes())[0]
        read = await read_notebook(Client(replay=True), [image])
        ref = await solve(client, read.question_text)
        for language in ["en", "hi", "hinglish"]:
            await diagnose(client, read, ref, language)


if __name__ == "__main__":
    asyncio.run(seed())
