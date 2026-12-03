"""Expose only public sample metadata and match seeded fixtures by their literal input."""

import json
from app.config import ROOT
from app.errors import Problem


def catalog():
    paths = sorted((ROOT / "demo_cache/curated").glob("*.json"))
    samples = []
    for path in paths:
        g = json.loads((ROOT / "samples" / (path.stem + ".expected.json")).read_text("utf-8"))
        samples.append({"id": path.stem, "title": g["title"], "question": g["question"]})
    ordered = sorted(
        samples, key=lambda s: ({"quadratic": 0, "expansion": 1, "linear": 2}.get(s["id"], 3), s["title"])
    )
    for index in sorted((ROOT / "demo_cache/recordings").glob("*/index.json")):
        info = json.loads(index.read_text("utf-8"))
        ordered.insert(0, {"id": index.parent.name, "title": info["title"], "question": info["question"]})
    return ordered


def source(sample):
    if sample not in {v["id"] for v in catalog()}:
        raise Problem("sample", "Choose a notebook from the sample shelf.", 404)
    index = ROOT / "demo_cache/recordings" / sample / "index.json"
    if index.is_file():
        return (ROOT / "samples" / json.loads(index.read_text("utf-8"))["photo"]).read_bytes(), {}
    return (
        (ROOT / "samples" / (sample + ".jpg")).read_bytes(),
        json.loads((ROOT / "demo_cache/curated" / (sample + ".json")).read_text("utf-8")),
    )


def practice_for_confirmed_question(question):
    for entry in catalog():
        if entry["question"] == question:
            path = ROOT / "demo_cache/curated" / (entry["id"] + ".json")
            if path.is_file():
                return json.loads(path.read_text("utf-8"))
    return {}
