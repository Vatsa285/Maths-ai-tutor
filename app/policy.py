"""Own every disclosure and escalation decision in an auditable pure state machine."""

from dataclasses import dataclass, replace
from app.schemas import ReplyAnalysis


@dataclass
class State:
    phase: str = "read"
    level: int = 0
    attempts_at_level: int = 0
    total_attempts: int = 0
    confusion_score: float = 0
    consecutive_vague: int = 0
    consecutive_ask_answer: int = 0
    consecutive_off: int = 0
    max_level_reached: int = 0
    help_used: int = 0
    error_index: int = 0
    style: tuple = ()
    low_trust: bool = False


def initial(d, checkable, low=False):
    level = 2 if d.error_class == "misconception" else 0 if checkable else 1
    phase = "done" if d.verdict == "correct" else "tutor"
    return State(level=level, max_level_reached=level, phase=phase, low_trust=low)


def advance(s, ceiling=6):
    target = min(s.level + 1, 3 if s.low_trust else ceiling)
    return replace(
        s,
        level=target,
        max_level_reached=max(target, s.max_level_reached),
        attempts_at_level=0 if target != s.level else s.attempts_at_level,
        help_used=s.help_used + 1,
    )


def can_reveal(s, allowed):
    return bool(
        allowed and s.phase == "tutor" and not s.low_trust and s.level == 6 and s.attempts_at_level >= 1
    )


def next_state(state, analysis: ReplyAnalysis | None, diagnosis=None, *, vague=False):
    s = replace(state, total_attempts=state.total_attempts + 1, style=())
    if s.total_attempts >= 40:
        return replace(s, phase="done"), "break"
    if analysis is None:
        if s.level >= 4 and not s.attempts_at_level:
            return s, "try_first"
        return advance(s), "hint"
    c = "off_topic" if analysis.injection_suspected else analysis.category
    s.consecutive_vague = s.consecutive_vague + 1 if vague else 0
    s.consecutive_ask_answer = s.consecutive_ask_answer + 1 if c == "asks_for_answer" else 0
    s.consecutive_off = s.consecutive_off + 1 if c == "off_topic" else 0
    if c == "off_topic":
        return s, "pause" if s.consecutive_off >= 3 else "redirect"
    if c == "emotional":
        return replace(s, style=("simplify",)), "empathy"
    if c in ("denies_hypothesis", "explains_own_thinking"):
        return s, "rediagnose"
    if analysis.reasoning_sound and (c == "correct_fix" or analysis.resolves_step):
        return replace(s, phase="redo"), "resolved"
    if c == "correct_fix" and not analysis.reasoning_sound:
        return s, "why"
    if c == "partial_fix":
        return replace(s, attempts_at_level=s.attempts_at_level + 1), "partial"
    if c == "asks_for_answer":
        if s.level >= 5:
            return s, "smaller"
        return advance(s, 5), "smaller"
    if c == "confused" or s.consecutive_vague >= 2:
        s.confusion_score = 0.55 + 0.45 * s.confusion_score
        s.style = ("analogy", "smaller_numbers") + (
            ("language_shift",) if analysis.language != "en" else ()
        )
        return advance(s), "yes_no" if s.consecutive_vague >= 2 else "hint"
    if c in ("new_mistake", "same_mistake"):
        s.attempts_at_level += 1
        if s.level in (3, 4) and s.attempts_at_level < 2 and s.confusion_score < 0.6:
            return s, "retry"
        return advance(s), "hint"
    return s, "prompt"
