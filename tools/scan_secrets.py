"""Scan deliverable files and commit patches without printing any matching secret."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
patterns = [
    rb"(?im)^[+ -]?(?:GEMINI|ANTHROPIC|OPENAI)_API_KEY[ \t]*=[ \t]*(?![\s#])\S+",
    rb"AI" + rb"za[0-9A-Za-z_-]{35}",
    rb"s" + rb"k-[A-Za-z0-9_-]{20,}",
    rb"s" + rb"k-ant-",
    rb"-----" + rb"BEGIN (?:[A-Z ]+ )?PRIVATE KEY",
    rb"""(?i)api[_-]?key\s*[:=]\s*['"][^'"\s]{5,}['"]""",
]


def scan():
    def git(*args):
        return subprocess.check_output(["git", "-C", str(ROOT), *args])

    paths = git("ls-files", "-co", "--exclude-standard", "-z").split(b"\0")
    blocks = [
        (p.decode(), (ROOT / p.decode()).read_bytes()) for p in paths if p and (ROOT / p.decode()).is_file()
    ]
    count = len(blocks)
    if "--tree-only" not in sys.argv:
        blocks.append(("commit history", git("log", "--all", "-p", "--no-ext-diff")))
    hits = [
        name for name, data in blocks if b"\0" not in data and any(re.search(p, data) for p in patterns)
    ]
    if hits:
        print("Potential secret in", ", ".join(hits))
        return 1
    scope = "working files" if "--tree-only" in sys.argv else "working files and full Git patch history"
    print(f"Clean: {count} {scope}.")
    return 0


if __name__ == "__main__":
    sys.exit(scan())
