"""Record only an author's explicitly supplied demo photos and validated model outputs."""

import argparse
import asyncio
import json
import re
from app.config import ROOT, Settings
from app.errors import Problem
from app.imaging import prepare
from app.llm.base import Client
from app.llm.cache import Cache
from app.pipeline.read import read_notebook
from app.pipeline.solve import solve
from app.pipeline.turn import begin, reply
from app.pipeline.twin import make_twin
from app.session import Session


async def record(name, language, interactive):
    if not re.fullmatch("[a-z0-9_]+", name):
        raise ValueError("Choose a bundled sample name.")
    photo = ROOT / "samples" / (name + ".jpg")
    if not photo.is_file():
        raise ValueError("The named notebook photo is missing from samples/.")
    cfg = Settings(llm_mode="record")
    if cfg.reason:
        raise ValueError("Configure a fresh server-side key and all three models in .env first.")
    dest = ROOT / "demo_cache/recordings" / ("recorded_" + name)
    dest.mkdir(parents=True, exist_ok=True)
    client = Client(cfg, record_allowed=True, cache=Cache(dest))
    client.exact_dialogue = True
    s = Session(llm=client, images=[prepare(photo.read_bytes())[0]], language=language)
    s.read = await read_notebook(client, s.images)
    if not s.read.legible or not s.read.is_maths or not s.read.question_text:
        raise ValueError("Choose a legible notebook with a question before recording.")
    if interactive:
        print("Check the literal reading locally before recording the dialogue.")
        print(s.read.question_text)
        for step in s.read.steps:
            print(step.id, step.text)
        if input("Use this exact reading? [y/N] ").strip().lower() != "y":
            return
    s.reference = await solve(client, s.read.question_text)
    opening = await begin(s)
    if interactive:
        print(opening["message"])
        while s.state.phase not in ("done", "twin"):
            text = input("Demo learner reply (or /hint, /stop): ").strip()
            if text == "/stop":
                return
            answer = await reply(s, None if text == "/hint" else text)
            print(answer["message"])
        if s.state.phase == "done" and s.action in ("correct", "complete", "reveal"):
            print("Twin:", await make_twin(s))
    index = {
        "title": "Recorded notebook · " + name.replace("_", " "),
        "question": s.read.question_text,
        "photo": photo.name,
    }
    (dest / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), "utf-8")
    print("Recorded sample available in the notebook shelf:", dest.name)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--photo", choices=["demo_student1", "demo_student2"])
    group.add_argument("--sample-set", action="store_true")
    parser.add_argument("--language", choices=["en", "hi", "hinglish"], default="en")
    args = parser.parse_args()
    if args.photo:
        await record(args.photo, args.language, True)
    else:
        for p in sorted((ROOT / "demo_cache/curated").glob("*.json")):
            await record(p.stem, args.language, False)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ValueError, Problem) as err:
        raise SystemExit(str(err)) from None
