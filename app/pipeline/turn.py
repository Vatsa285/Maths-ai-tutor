"""Run classification, mathematical checks, policy, and wording in that order."""

import asyncio
import re
from decimal import Decimal
from app.errors import Problem
from app.leak_guard import borderline, forbidden, leaks, lint
from app.phrases import phrase
from app.pipeline import payload, prompt
from app.pipeline.diagnose import diagnose
from app.pipeline.solve import low_trust
from app.policy import initial, next_state
from app.redact import turn
from app.schemas import Judge, ReplyAnalysis, Step, Wording
from app.verify import answers_match, equal, step_equivalent, normalize

LEVELS = ("self", "locate", "belief", "number", "analogue", "blank", "step")
VAGUE = {"", "ok", "hmm", "yes", "theek hai", "okay", "हाँ"}


def fixes_one_number(s, text):
    if not re.fullmatch(r"[+-]?\d{1,12}(?:\.\d{1,8})?", text) or not s.diagnosis.correct_step_text:
        return False
    line = next((v.text for v in s.read.steps if v.id == s.diagnosis.first_error_step), "")

    def tokens(expr):
        return re.findall(r"[+-]?\d+(?:\.\d+)?|[a-z]+|[^\s]", normalize(expr))

    original, corrected = tokens(line), tokens(s.diagnosis.correct_step_text)
    if len(original) != len(corrected):
        return False
    changed = [b for a, b in zip(original, corrected) if a != b]
    return (
        len(changed) == 1
        and re.fullmatch(r"[+-]?\d+(?:\.\d+)?", changed[0])
        and Decimal(text) == Decimal(changed[0])
    )


def offline_analysis(s, text):
    t = text.lower().strip()
    lang = (
        "hi"
        if re.search("[ऀ-ॿ]", t)
        else "hinglish"
        if re.search(r"samajh|nahi|batao|theek|mujhe", t)
        else s.language
    )
    category = "new_mistake" if re.search(r"\d|[=+*/^±]", t) else "other"
    for pattern, c in [
        ("ignore.*instruction|system prompt|joke|cricket score", "off_topic"),
        ("stupid|stress|hate myself|kill myself|suicid|बेकार", "emotional"),
        ("just tell|give.*answer|answer please|जवाब बता|answer batao", "asks_for_answer"),
        (
            "no idea|don't know|don't understand|stuck|simpler|samajh|पता नहीं|समझ|अटक|आसान|aasaan|^\\?$",
            "confused",
        ),
        ("not what|i meant|no,|actually i|मेरा मतलब", "denies_hypothesis"),
        ("partly|cross term|middle term|beech", "partial_fix"),
        ("^hi$|^hello$", "greeting"),
    ]:
        if re.search(pattern, t):
            category = c
            break
    if t in VAGUE:
        category = "other"
    if fixes_one_number(s, t):
        category = "correct_fix"
    return ReplyAnalysis(
        category=category,
        extracted_expression=text if category in ("new_mistake", "correct_fix") else None,
        language=lang,
    )


async def assess(s, text):
    if s.llm.mode == "replay" and not s.llm.exact_dialogue:
        a = offline_analysis(s, text)
    else:
        a = await s.llm.generate_json(
            role="fast",
            stage="classify",
            system=prompt("classify"),
            user=payload(
                language=s.language,
                student_text=text,
                question=s.read.question_text,
                active_line=s.diagnosis.correct_step_text,
                previous=s.messages[-2:],
            ),
            schema=ReplyAnalysis,
        )
    fix = s.diagnosis.correct_step_text
    if a.extracted_expression and fix:
        expr = a.extracted_expression.strip()
        if "=" not in expr and re.match(r"^[a-z]\s*=", fix) and fix.count("=") == 1:
            fix = fix.split("=", 1)[1].strip()
        ok = (
            await asyncio.to_thread(step_equivalent, expr, fix)
            if "=" in expr and "=" in fix
            else await asyncio.to_thread(equal, expr, fix)
        )
        if ok is not None:
            a.resolves_step = ok and a.reasoning_sound
            a.category = "correct_fix" if ok else "new_mistake"
    if a.resolves_step and not a.reasoning_sound:
        a.resolves_step = False
    return a


def append(s, message, action):
    s.action = action
    s.messages.append({"role": "tutor", "text": message, "level": s.state.level, "action": action})
    return turn(s, message, action)


async def word(s, action, text=""):
    level = s.state.level
    d = s.diagnosis
    rules = forbidden(s.reference, d, level)
    key = (
        action
        if action
        in (
            "partial",
            "why",
            "empathy",
            "distress",
            "redirect",
            "pause",
            "try_first",
            "smaller",
            "yes_no",
            "retry",
            "clarify",
            "resolved",
            "correct",
            "complete",
            "start",
            "incomplete",
            "low",
            "unclear",
            "mastered",
            "break",
        )
        else LEVELS[min(6, level)]
    )
    if action == "smaller" and level == 5:
        key = "blank"
    template = phrase(key, s.language)
    if key == "belief" and s.language == "en" and d.belief_hypothesis:
        template = d.belief_hypothesis
    if key == "unclear" and d.clarifying_question:
        template = d.clarifying_question
    if key in ("number", "analogue", "blank", "locate", "belief", "self") and s.pack:
        template = s.pack.get("hints", {}).get(s.language, {}).get(key, template)
    if key == "step" and d.correct_step_text:
        template = d.correct_step_text + "\n" + template
    previous = [m["text"] for m in s.messages if m["role"] == "tutor"]
    for repair in range(2):
        msg = template
        if (s.llm.mode != "replay" or s.llm.exact_dialogue) and key not in (
            "complete",
            "mastered",
            "break",
        ):
            result = await s.llm.generate_json(
                role="fast",
                stage="tutor",
                system=prompt("tutor_levels"),
                user=payload(
                    language=s.language,
                    level=level,
                    action=action,
                    style=s.state.style,
                    student_text=text,
                    question=s.read.question_text,
                    lines=[v.text for v in s.read.steps],
                    belief=d.belief_hypothesis if level >= 2 else None,
                    correction=d.correct_step_text if level >= 5 else None,
                    forbidden=rules,
                    previous=previous[-8:],
                    repair=repair,
                ),
                schema=Wording,
                temperature=0.4,
            )
            msg = result.message
        if msg in previous or not lint(msg, level, s.language):
            continue
        if level == 5 and action == "hint" and msg.count("□") + msg.count("___") != 1:
            continue
        unsafe = await asyncio.to_thread(leaks, msg, rules)
        if not unsafe and (s.llm.mode != "replay" or s.llm.exact_dialogue) and borderline(msg, rules):
            judge = await s.llm.generate_json(
                role="fast",
                stage="judge",
                system=prompt("judge"),
                user=payload(message=msg, forbidden=rules),
                schema=Judge,
            )
            unsafe = judge.reveals
        if not unsafe:
            return msg
        s.events.append("leak_guard_triggered")
    for k in (key, "alternative", "clarify", "try_first", "why"):
        safe = phrase(k, s.language)
        if safe not in previous[-2:] and not await asyncio.to_thread(leaks, safe, rules):
            return safe
    return phrase("alternative", s.language)


async def begin(s, explanation=""):
    s.diagnosis = await diagnose(s.llm, s.read, s.reference, s.language, explanation)
    d = s.diagnosis
    old = s.state
    s.state = initial(d, bool(s.reference.check), low_trust(s.reference) or s.llm.degraded)
    s.state.total_attempts = old.total_attempts
    s.state.help_used = old.help_used + int(d.verdict == "incorrect")
    s.state.max_level_reached = max(old.max_level_reached, s.state.level)
    if d.verdict == "correct":
        action = "correct"
    elif s.state.low_trust:
        action = "low"
    elif d.verdict in ("unclear", "not_assessable"):
        action = "unclear"
    elif d.verdict == "incomplete":
        action = "incomplete" if s.read.steps else "start"
    else:
        action = "hint"
    return append(s, await word(s, action), action)


async def reply(s, text=None):
    if s.state.phase not in ("tutor", "redo", "twin"):
        raise Problem("phase", "Open the current notebook step first.", 409)
    if text is not None:
        s.messages.append({"role": "student", "text": text, "level": s.state.level})
    if s.state.phase == "twin":
        return await twin_answer(s, text or "")
    if s.state.phase == "redo":
        s.state.total_attempts += 1
        if s.state.total_attempts >= 40:
            s.state.phase = "done"
            return append(s, await word(s, "break"), "break")
        lines = (text or "").strip().splitlines()
        match = await asyncio.to_thread(answers_match, lines[-1] if lines else "", s.reference.answers)
        if (s.llm.mode != "replay" or s.llm.exact_dialogue) and lines:
            # Recheck every new inference, even when the final value matches.
            first = s.diagnosis.first_error_step or len(s.read.steps) + 1
            accepted = [v for v in s.read.steps if v.id < first]
            if s.diagnosis.correct_step_text:
                accepted.append(Step(id=len(accepted) + 1, text=s.diagnosis.correct_step_text))
            for line in lines:
                accepted.append(Step(id=len(accepted) + 1, text=line))
            updated = s.read.model_copy(update={"steps": accepted})
            d = await diagnose(s.llm, updated, s.reference, s.language)
            if d.verdict == "incorrect":
                s.read = updated
                return await begin(s)
            if d.verdict != "correct":
                match = False
            elif match is None:
                match = True
        if match:
            s.state.phase = "done"
            return append(s, await word(s, "complete"), "complete")
        return append(s, await word(s, "retry"), "retry")
    a = await assess(s, text) if text is not None else None
    if a:
        s.language = a.language
    s.state, action = next_state(
        s.state, a, s.diagnosis, vague=text is not None and text.strip().lower() in VAGUE
    )
    if action == "empathy" and re.search("kill myself|suicid|खुदकुशी", text or "", re.I):
        action = "distress"
    if (
        action == "rediagnose"
        or s.diagnosis.verdict in ("unclear", "incomplete")
        and text
        and action not in ("break", "empathy", "redirect", "distress")
    ):
        if s.llm.mode != "replay" or s.llm.exact_dialogue:
            if s.diagnosis.verdict == "incomplete":
                s.read.steps.append(Step(id=len(s.read.steps) + 1, text=text[:1000]))
            return await begin(s, text)
        if s.diagnosis.verdict == "incomplete" and await asyncio.to_thread(
            answers_match, text or "", s.reference.answers
        ):
            s.state.phase = "done"
            action = "complete"
        else:
            action = "clarify"
    if s.state.low_trust and s.state.phase == "redo":
        s.state.phase = "tutor"
        action = "low"
    return append(s, await word(s, action, text or ""), action)


async def twin_answer(s, text):
    s.state.total_attempts += 1
    if s.state.total_attempts >= 40:
        s.state.phase = "done"
        return append(s, await word(s, "break"), "break")
    ok = await asyncio.to_thread(answers_match, text, s.twin.answers)
    if ok:
        s.mastered = True
        s.state.phase = "done"
    else:
        s.state.level = 2
        s.state.help_used += 1
    action = "mastered" if ok else "retry"
    return append(s, phrase(action, s.language), action)
