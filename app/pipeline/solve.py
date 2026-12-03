"""Obtain two independent references without showing either solver the student's work."""

import asyncio
from app.pipeline import prompt, payload
from app.schemas import Reference
from app.verify import answers_match, check_spec


async def solve(llm, question):
    async def sample(method):
        return await llm.generate_json(
            role="reason",
            stage="solve",
            system=prompt("solve"),
            user=payload(question=question, approach=method),
            schema=Reference,
        )

    a, b = await asyncio.gather(sample("derive"), sample("check independently"))
    agreement = await asyncio.to_thread(answers_match, a.answers, b.answers)
    checked = await asyncio.to_thread(check_spec, a.check, a.answers)
    if agreement is True and checked is not False:
        a.verified = "sympy" if checked is True else "two_samples"
        return a
    c = await sample("resolve disagreement independently")
    for other in (a, b):
        if (
            await asyncio.to_thread(answers_match, c.answers, other.answers)
            and await asyncio.to_thread(check_spec, c.check, c.answers) is not False
        ):
            c.verified = (
                "sympy"
                if await asyncio.to_thread(check_spec, c.check, c.answers) is True
                else "two_samples"
            )
            return c
    c.verified = "disagree"
    return c


def low_trust(ref):
    return (
        ref.verified not in ("sympy", "two_samples")
        or not ref.well_posed
        or ref.answer_type in ("proof", "construction")
    )
