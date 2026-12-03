"""Each stage has a narrow input and a versioned prompt."""

import json
from app.config import ROOT


def prompt(name):
    return (ROOT / "app" / "prompts" / (name + ".md")).read_text(encoding="utf-8").strip()


def payload(**kwargs):
    return json.dumps(kwargs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
