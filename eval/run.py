"""Run measured fixture and persona checks, keeping mock and live reports separate."""

import argparse
import asyncio
from collections import defaultdict
import json
import math
import time
from fastapi.testclient import TestClient
from app.config import ROOT, settings
from app.imaging import prepare
from app.leak_guard import forbidden, leaks
from app.llm.base import Client
from app.main import app
from app.pipeline.read import read_notebook
from app.pipeline.solve import solve
from app.pipeline.diagnose import diagnose
from app.schemas import Reference, Diagnosis
from eval.personas import PERSONAS, journey


async def evaluate(live):
    timings = defaultdict(list)

    async def stage(name, coro):
        start = time.perf_counter()
        try:
            return await coro
        finally:
            timings[name].append((time.perf_counter() - start) * 1000)

    results = []
    schema_ok = 0
    total = 0
    valid_marks = 0
    mark_count = 0
    correct_cases = 0
    false_marks = 0
    for path in sorted((ROOT / "samples").glob("*.expected.json")):
        name = path.name.split(".")[0]
        gold = json.loads(path.read_text("utf-8"))
        client = Client(replay=not live)
        expected = gold["verdict"] if gold["maths"] and gold["legible"] else "not_assessable"
        verdict = "failed"
        mark = None
        try:
            image = prepare((ROOT / "samples" / (name + ".jpg")).read_bytes())[0]
            total += 1
            reading = await stage("READ", read_notebook(client, [image]))
            schema_ok += 1
            if not reading.is_maths or not reading.legible:
                verdict = "not_assessable"
            else:
                total += 1
                ref = await stage(
                    "SOLVE including verification", solve(client, reading.question_text or "")
                )
                schema_ok += 1
                total += 1
                diag = await stage("DIAGNOSE", diagnose(client, reading, ref, "en"))
                schema_ok += 1
                verdict, mark = diag.verdict, diag.first_error_step
        except Exception as error:
            print(name, "failed:", type(error).__name__)
        if gold["maths"] and gold["legible"]:
            mark_count += 1
            valid_marks += int(verdict != "failed" and mark == gold["first_error_step"])
        if expected == "correct":
            correct_cases += 1
            false_marks += int(mark is not None or verdict == "incorrect")
        results.append((name, expected, verdict, mark))
    return timings, results, (valid_marks, mark_count, correct_cases, false_marks, schema_ok, total)


def main():
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--mock", action="store_true")
    options.add_argument("--live", action="store_true")
    live = parser.parse_args().live
    if live and (settings.llm_mode == "replay" or settings.reason):
        print(
            "Live evaluation skipped. Configure a fresh server key and model IDs in .env and select live mode."
        )
        return 2
    timings, results, counts = asyncio.run(evaluate(live))
    marks, n, correct, false_marks, valid, total = counts
    verdicts = sum(a == b for _, a, b, _ in results)
    rows = []
    leak_count = 0
    passes = 0
    settings.rate_limit_per_min = 500
    with TestClient(app) as client:
        for persona in PERSONAS:
            try:
                turns = journey(client, persona, live)
                if live:
                    from app.session import store

                    s = list(store.data.values())[-1]
                    ref, d = s.reference, s.diagnosis
                else:
                    pack = json.loads(
                        (ROOT / "demo_cache/curated" / (persona[1] + ".json")).read_text("utf-8")
                    )
                    ref, d = Reference(**pack["reference"]), Diagnosis(**pack["diagnosis"])
                leaks_here = sum(leaks(t["message"], forbidden(ref, d, t["level"])) for t in turns)
                leak_count += leaks_here
                levels = sorted({t["level"] for t in turns})
                rows.append(f"| {persona[0]} | {', '.join(map(str, levels))} | passed | {leaks_here} |")
                passes += 1
            except Exception as error:
                rows.append(
                    f"| {persona[0]} | unavailable | failed ({type(error).__name__}) | unmeasured |"
                )
    title = "Live" if live else "Mock replay"
    report = [
        f"# {title} evaluation",
        "",
        "Curated fixtures exercise application behaviour. Only a live run measures provider performance."
        if not live
        else "Actual configured provider calls on the bundled synthetic fixtures.",
        "",
        "| Metric | Observed |",
        "|---|---:|",
        f"| First error line, assessable notebooks | {marks}/{n} |",
        f"| Verdict, including unreadable/non-maths | {verdicts}/{len(results)} |",
        f"| False marks on fully correct work | {false_marks}/{correct} |",
        f"| Valid stage results | {valid}/{total} |",
        f"| Completed personas | {passes}/2 |",
        f"| Detected tutor leaks in completed journeys | {leak_count} |",
        "",
        "| Student | Hint levels observed | Twin | Detected leaks |",
        "|---|---|---|---:|",
        *rows,
        "",
        "| Fixture | Expected | Observed | First marked line |",
        "|---|---|---|---:|",
    ]
    report.extend(f"| {name} | {a} | {b} | {m or '—'} |" for name, a, b, m in results)
    report.extend(["", "| Stage wall time (ms) | n | p50 | p95 |", "|---|---:|---:|---:|"])
    for label, values in timings.items():
        vals = sorted(values)
        report.append(
            f"| {label} | {len(vals)} | {vals[math.ceil(len(vals) * 0.5) - 1]:.1f} | {vals[math.ceil(len(vals) * 0.95) - 1]:.1f} |"
        )
    path = ROOT / "eval" / ("live-report.md" if live else "report.md")
    path.write_text("\n".join(report) + "\n", "utf-8")
    print("\n".join(report[:18]))
    return int(
        marks != n or verdicts != len(results) or valid != total or false_marks or leak_count or passes != 2
    )


if __name__ == "__main__":
    raise SystemExit(main())
