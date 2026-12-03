"""Only offer a fresh problem whose private answer passes an independent check."""

import asyncio
from app.errors import Problem
from app.pipeline import payload, prompt
from app.schemas import Twin
from app.verify import check_spec


async def make_twin(s):
    if s.twins >= 2:
        raise Problem("twin_cap", "You have practised twice. Start a new notebook.", 409)
    for attempt in range(3):
        if s.pack:
            t = Twin.model_validate(s.pack["twin"])
        else:
            t = await s.llm.generate_json(
                role="fast",
                stage="twin",
                system=prompt("twin"),
                user=payload(
                    question=s.read.question_text,
                    trap=s.diagnosis.error_type,
                    language=s.language,
                    attempt=attempt,
                ),
                schema=Twin,
            )
        if t.problem != s.read.question_text and await asyncio.to_thread(check_spec, t.check, t.answers):
            s.twin = t
            s.twins += 1
            s.state.phase = "twin"
            return t.problem
    raise Problem(
        "twin_unverified", "I could not verify a practice question. You can start a new notebook.", 409
    )
