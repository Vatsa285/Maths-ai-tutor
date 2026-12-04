"""Require usable step IDs and seek another opinion before marking uncertain work."""

import asyncio
import re
from app.errors import LLMOutputError, Problem, RECOVERABLE_PROVIDER_ERRORS
from app.pipeline import payload, prompt
from app.pipeline.solve import equation_in_question, low_trust
from app.schemas import Diagnosis
from app.verify import (
    answers_match,
    arithmetic_error,
    line_roots,
    normalize,
    parse_safe,
    same_solution_set,
    step_equivalent,
)


def valid(d, ids):
    marked = set(d.sound_steps + d.followthrough_steps + [e.step for e in d.additional_errors])
    return marked <= ids and (
        (d.first_error_step in ids and d.first_error_step not in d.sound_steps + d.followthrough_steps)
        if d.verdict == "incorrect"
        else d.first_error_step is None
    )


def linear_evidence(steps, ref, eligible, question=""):
    """Check equation transformations against the stated equation and its real roots."""
    spec = ref.check
    if not steps or not ref.well_posed:
        return set(), None
    stated = equation_in_question(question or "")
    if stated:
        anchor, var, roots = stated
    elif spec and spec.kind == "equation" and ref.verified == "sympy":
        anchor, var = f"{spec.lhs}={spec.rhs}", spec.var
        roots = line_roots(anchor, var)
    else:
        return set(), None
    if not re.fullmatch("[a-z]", var) or not roots or len(roots) > 8:
        return set(), None
    sound = set()
    for step in steps:
        eq = normalize(step.text)
        if not re.search(rf"\b{var}\b|\d{var}\b", eq) or "=" not in eq:
            continue
        actual = line_roots(eq, var)
        if actual is None:
            continue
        if answers_match(actual, roots):
            sound.add(step.id)
            continue
        if step.id not in eligible:
            continue
        lhs, _, rhs = eq.partition("=")
        lhs = lhs.strip()
        # A single correct root can be one branch of a valid method. Trial values
        # and written checks may also differ from the solution set.
        if lhs == var and actual and all(any(answers_match([a], [root]) for root in roots) for a in actual):
            continue
        isolated = lhs == var and ("±" in eq or "+-" in eq or "+/-" in eq or step.kind == "conclusion")
        if not sound and not isolated:
            continue
        if len(roots) > 1 and (not actual or len(actual) != len(roots)):
            continue
        correction = None
        if len(roots) == 1 and var in lhs and var not in rhs and "**" not in lhs:
            rhs = parse_safe(lhs.replace(var, "(" + roots[0] + ")"))
            if rhs is not None:
                correction = f"{lhs} = {rhs}"
        elif lhs == var and len(roots) > 1:
            # Preserve the learner's setup when changing just one sign repairs both roots.
            repaired = []
            for sign in re.finditer(r"(?<!\+)[+-](?=\d)", rhs):
                if rhs[max(0, sign.start() - 1) : sign.start()] in ("±", "/"):
                    continue
                trial = (
                    f"{lhs} =" + rhs[: sign.start()] + ("+" if sign[0] == "-" else "-") + rhs[sign.end() :]
                )
                if answers_match(line_roots(trial, var) or [], roots):
                    repaired.append(trial)
            if len(repaired) == 1:
                correction = repaired[0]
        return sound, Diagnosis(
            verdict="incorrect",
            first_error_step=step.id,
            error_class="slip",
            correct_step_text=correction,
            sound_steps=sorted(sound),
        )
    return sound, None


def local_evidence(steps, ref, eligible, question):
    sound, equation = linear_evidence(steps, ref, eligible, question)
    for step in steps:
        if equation and step.id >= equation.first_error_step:
            break
        if step.id not in eligible:
            continue
        text = normalize(step.text)
        # A bare contradiction can be an intentional proof step. Check explicit calculations.
        if not re.search(r"\d\s*[-+*/]\s*[(\d]", text):
            continue
        left, _, rest = text.partition("=")
        prefix = ""
        if re.fullmatch("[A-Za-z]", left.strip()):
            prefix, text = left.strip() + " = ", rest
        wrong = arithmetic_error(text)
        if wrong:
            answer, index = wrong
            corrected = " = ".join([*text.split("=")[:index], answer])
            return sound, Diagnosis(
                verdict="incorrect",
                first_error_step=step.id,
                error_type="arithmetic",
                error_class="slip",
                correct_step_text=prefix + corrected,
                sound_steps=sorted(line for line in sound if line < step.id),
            )
    return sound, equation


async def diagnose(llm, read, ref, language, explanation="", *, eligible=None, revisions=None):
    steps = [s for s in read.steps if not s.struck_out and s.kind in ("work", "conclusion")]
    if not steps:
        return Diagnosis(verdict="incomplete")
    ids = {s.id for s in steps}
    targets = ids if eligible is None else ids & eligible
    live = getattr(llm, "mode", "replay") != "replay" or getattr(llm, "exact_dialogue", False)
    sound, confirmed = (
        await asyncio.to_thread(local_evidence, steps, ref, targets, read.question_text)
        if live
        else (set(), None)
    )
    if (
        not confirmed
        and sound == ids
        and ref.check
        and ref.check.kind == "equation"
        and normalize(steps[-1].text).partition("=")[0].strip() == ref.check.var
        and not any(step.confidence < 0.7 or step.uncertain for step in steps)
    ):
        return Diagnosis(verdict="correct", sound_steps=sorted(sound), final_answer_correct=True)
    compare = step_equivalent if live and not getattr(llm, "legacy_dialogue", False) else same_solution_set
    evidence = []
    for a, b in zip(steps, steps[1:]):
        if "=" in a.text and "=" in b.text:
            same = await asyncio.to_thread(compare, a.text, b.text)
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
    if eligible is not None:
        context.update(remaining_line_ids=sorted(targets), accepted_corrections=revisions)
    if live and not getattr(llm, "legacy_dialogue", False):
        context["marking_rule"] = (
            "Find the earliest independent invalid inference on an eligible line. "
            "Check the actual operation against the previous line, including when a later mistake cancels it. "
            "Accept alternate valid methods. A consequence of an earlier error alone is follow-through. "
            "Treat accepted corrections as established. Never flag an accepted or carried-forward line."
        )
        if confirmed:
            context["verified_first_non_equivalent_equation"] = confirmed.first_error_step

    async def ask(review):
        input_data = context.copy()
        if review == "independent review" and low_trust(ref) and live:
            input_data.pop("reference")
            input_data["review_scope"] = (
                "Inspect the written operations independently. If a line is incorrect, locate the first "
                "definite invalid operation using the confirmed question and adjacent lines. A missing "
                "final answer or an unfamiliar method is insufficient evidence of an error."
            )
        for attempt in range(1 if confirmed else 2):
            try:
                d = await llm.generate_json(
                    role="reason",
                    stage="diagnose",
                    system=prompt("diagnose"),
                    user=payload(**input_data, review=review, repair=attempt),
                    schema=Diagnosis,
                )
            except Problem as err:
                if confirmed and err.error["code"] in RECOVERABLE_PROVIDER_ERRORS:
                    return confirmed
                raise
            if (
                valid(d, ids)
                and (d.first_error_step is None or d.first_error_step in targets - sound)
                and (not confirmed or d.first_error_step == confirmed.first_error_step)
            ):
                if (
                    confirmed
                    and confirmed.correct_step_text
                    and (
                        not d.correct_step_text
                        or (
                            confirmed.error_type != "arithmetic"
                            and await asyncio.to_thread(
                                step_equivalent, confirmed.correct_step_text, d.correct_step_text
                            )
                            is not True
                        )
                    )
                ):
                    d.correct_step_text = confirmed.correct_step_text
                return d
        if confirmed:
            return confirmed
        if live:
            return Diagnosis(verdict="unclear", confidence=0.5)
        raise LLMOutputError()

    d = await ask("first")
    agreed = False
    if not confirmed and (d.confidence < 0.8 or (live and d.verdict == "incorrect")):
        second = await ask("independent review")
        agreed = (
            d.verdict == second.verdict == "incorrect"
            and d.first_error_step == second.first_error_step
            and min(d.confidence, second.confidence) >= 0.8
        )
        if second.first_error_step != d.first_error_step:
            d.confidence = min(d.confidence, 0.5)
    uncertain = not explanation and any(
        s.id == d.first_error_step and (s.confidence < 0.7 or s.uncertain) for s in steps
    )
    if confirmed and not uncertain:
        return d if d.confidence >= 0.6 else confirmed
    if uncertain or (
        not confirmed and ((low_trust(ref) or llm.degraded) and not agreed or d.confidence < 0.6)
    ):
        return Diagnosis(
            verdict="unclear", confidence=min(0.5, d.confidence), clarifying_question=d.clarifying_question
        )
    return d
