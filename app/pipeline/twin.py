"""Only offer a fresh problem whose private answer passes an independent check."""

import asyncio
import re
from app.errors import Problem, RECOVERABLE_PROVIDER_ERRORS
from app.phrases import phrase
from app.pipeline import payload, prompt
from app.schemas import Twin
from app.verify import answers_match, check_spec, normalize, solve_equation


async def equation_variant(s, previous):
    """Keep practice available during a provider failure when the algebra is checkable locally."""
    previous_check = previous.check if previous else None
    check = previous_check if previous_check and previous_check.kind == "equation" else s.reference.check
    if not check or check.kind != "equation" or not re.fullmatch("[a-z]", check.var):
        return None
    if check is s.reference.check and s.reference.verified != "sympy":
        return None
    var = check.var
    variable = re.compile(rf"(?<![A-Za-z]){var}(?![A-Za-z])")
    for offset in (2, 3):
        lhs = variable.sub(f"({var} - {offset})", check.lhs)
        rhs = variable.sub(f"({var} - {offset})", check.rhs)
        answers = await asyncio.to_thread(solve_equation, lhs, rhs, var)
        if not answers or answers == ["all real numbers"]:
            continue
        if previous and await asyncio.to_thread(answers_match, answers, previous.answers):
            continue
        equation = f"{lhs} = {rhs}".replace("**", "^")
        return Twin(
            problem=phrase("equation_twin", s.language).format(var=var, equation=equation),
            answers=answers,
            check=check.model_copy(update={"lhs": lhs, "rhs": rhs}),
        )
    return None


async def make_twin(s):
    previous = s.twin

    def activate(t):
        s.twin = t
        s.twins += 1
        s.state.phase = "twin"
        return t.problem

    failure = None
    for attempt in range(3):
        if s.pack:
            t = Twin.model_validate(s.pack["second_twin" if previous else "twin"])
        else:
            context = dict(
                question=s.read.question_text,
                trap=s.diagnosis.error_type,
                language=s.language,
                attempt=attempt,
            )
            if previous:
                context["previous_problem"] = previous.problem
            try:
                t = await s.llm.generate_json(
                    role="fast",
                    stage="twin",
                    system=prompt("twin")
                    + (
                        "\nThe next twin must have a different setup and different answers from previous_problem."
                        if previous
                        else ""
                    ),
                    user=payload(**context),
                    schema=Twin,
                )
            except Problem as err:
                if err.error["code"] not in RECOVERABLE_PROVIDER_ERRORS and not (
                    previous and err.error["code"] == "cache_miss"
                ):
                    raise
                failure = err
                break
        normalized = "".join(normalize(t.problem).lower().rstrip(".?").split())
        originals = [s.read.question_text, previous.problem] if previous else [s.read.question_text]
        if (
            normalized
            not in {"".join(normalize(problem).lower().rstrip(".?").split()) for problem in originals}
            and (not previous or not await asyncio.to_thread(answers_match, t.answers, previous.answers))
            and await asyncio.to_thread(check_spec, t.check, t.answers)
        ):
            return activate(t)
    fallback = await equation_variant(s, previous)
    if fallback:
        return activate(fallback)
    if failure:
        raise failure
    raise Problem(
        "twin_unverified", "I could not verify the next practice problem. Try opening it again.", 409
    )
