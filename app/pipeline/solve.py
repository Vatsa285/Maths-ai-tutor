"""Obtain two independent references without showing either solver the student's work."""

import asyncio
import re
from app.errors import Problem, RECOVERABLE_PROVIDER_ERRORS
from app.pipeline import prompt, payload
from app.schemas import Check, Reference, RefStep
from app.verify import answers_match, check_spec, line_roots, normalize


def equation_in_question(question):
    """Extract a single unrestricted equation from a direct solve instruction."""
    question = normalize(question)
    command = re.fullmatch(
        r"(?:solve(?:\s+for\s+([a-z]))?|find\s+the\s+(?:real\s+)?(?:roots|solutions)\s+of)"
        r"\s*[: ]\s*([\da-z.()*/+\-=\s]+?)(?:\s+(?:by|using)\s+(?:the\s+)?"
        r"(?:quadratic formula|factorization|factorisation|completing the square))?[.?]?",
        question,
        re.I,
    )
    if not command:
        return None
    target, equation = command.groups()
    variables = set(re.findall("[a-z]", equation.lower()))
    if equation.count("=") != 1 or len(variables) != 1 or target and target.lower() not in variables:
        return None
    var = variables.pop()
    equation = equation.strip().lower()
    values = line_roots(equation, var)
    return (equation, var, values) if values else None


async def solve(llm, question):
    async def sample(method):
        return await llm.generate_json(
            role="reason",
            stage="solve",
            system=prompt("solve"),
            user=payload(question=question, approach=method),
            schema=Reference,
        )

    guided = getattr(llm, "mode", "replay") != "replay" and not getattr(llm, "legacy_dialogue", False)
    independent = await asyncio.to_thread(equation_in_question, question) if guided else None
    if independent:
        equation, var, roots = independent
        lhs, rhs = equation.split("=")
        check = Check(kind="equation", lhs=lhs.strip(), rhs=rhs.strip(), var=var)
        try:
            result = await sample("derive")
            if await asyncio.to_thread(answers_match, result.answers, roots):
                result.check, result.verified = check, "sympy"
                return result
        except Problem as err:
            if err.error["code"] not in RECOVERABLE_PROVIDER_ERRORS:
                raise
        # The bounded checker already solved the exact equation stated by the learner.
        final = f"{var} = " + " or ".join(roots)
        return Reference(
            topic="Equation solving",
            answer_type="roots" if len(roots) > 1 else "numeric",
            answers=roots,
            steps=[RefStep(text=equation), RefStep(text=final)],
            check=check,
            verified="sympy",
        )

    a, b = await asyncio.gather(sample("derive"), sample("check independently"))
    agreement = await asyncio.to_thread(answers_match, a.answers, b.answers)
    checked = await asyncio.to_thread(check_spec, a.check, a.answers)
    # Either independent solution may have the usable check when both answers agree.
    if (
        agreement is True
        and checked is not True
        and await asyncio.to_thread(check_spec, b.check, b.answers)
    ):
        b.verified = "sympy"
        return b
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
