"""Address replay entries by exact prompt and picture content, without storing inputs."""

import hashlib
import json
from pathlib import Path
from uuid import uuid4

from app.config import ROOT
from app.errors import Problem


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cache_key(stage, role, system, user, images, schema):
    fields = [stage, role, system, user, [digest(x) for x in images], schema.__name__]
    return digest(json.dumps(fields, ensure_ascii=False).encode())


class Cache:
    def __init__(self, directory: Path = ROOT / "demo_cache"):
        self.directory = directory

    def read(self, key, schema):
        path = self.directory / (key + ".json")
        if not path.is_file():
            raise Problem(
                "cache_miss",
                "This offline demo only knows the recorded sample problems. Try a sample or use live mode.",
                409,
            )
        return schema.model_validate_json(path.read_bytes())

    def write(self, key, data):
        self.directory.mkdir(exist_ok=True)
        path = self.directory / (key + ".json")
        temp = path.with_suffix("." + uuid4().hex + ".tmp")
        temp.write_text(data.model_dump_json(), encoding="utf-8")
        temp.replace(path)
