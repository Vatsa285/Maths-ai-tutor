"""Require usable step IDs and seek another opinion before marking uncertain work."""

import asyncio
from app.errors import LLMOutputError
from app.pipeline import payload, prompt
from app.pipeline.solve import low_trust
from app.schemas import Diagnosis
from app.verify import step_equivalent


def valid(d, ids):
    marked = set(d.sound_steps + d.followthrough_steps + [e.step for e in d.additional_errors])
    return marked <= ids and (
        (d.first_error_step in ids and d.first_error_step not in d.sound_steps + d.followthrough_steps)
        if d.verdict == "incorrect"
        else d.first_error_step is None
    )


async def diagnose(llm, read, ref, language, explanation=""):
    steps = [s for s in read.steps if not s.struck_out and s.kind in ("work", "conclusion")]
    if not steps:
        return Diagnosis(verdict="incomplete")
    ids = {s.id for s in steps}
    evidence = []
    for a, b in zip(steps, steps[1:]):
        if "=" in a.text and "=" in b.text:
            same = await asyncio.to_thread(step_equivalent, a.text, b.text)
            if same is not None:
                evidence.append([a.id, b.id, same])
    context = dict(
        question=read.question_text,
        steps=[{"id": s.id, "text": s.text} for s in steps],
        reference=ref.model_dump(),
        language=language,
        explanation=explanation,
        evidence=evidence,
    )

    async def ask(review):
        for attempt in range(2):
            d = await llm.generate_json(
                role="reason",
                stage="diagnose",
                system=prompt("diagnose"),
                user=payload(**context, review=review, repair=attempt),
                schema=Diagnosis,
            )
            if valid(d, ids):
                return d
        raise LLMOutputError()

    d = await ask("first")
    if d.confidence < 0.8:
        second = await ask("independent review")
        if second.first_error_step != d.first_error_step:
            d.confidence = min(d.confidence, 0.5)
    uncertain = not explanation and any(
        s.id == d.first_error_step and (s.confidence < 0.7 or s.uncertain) for s in steps
    )
    if low_trust(ref) or llm.degraded or uncertain or d.confidence < 0.6:
        return Diagnosis(
            verdict="unclear", confidence=min(0.5, d.confidence), clarifying_question=d.clarifying_question
        )
    return d
