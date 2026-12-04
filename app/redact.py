"""Construct student-visible views by allowlist; private solutions never enter restore or debug."""

from app.policy import can_reveal
from app.config import settings
from app.schemas import PublicRead, PublicDiagnosis, PublicTurn
from app.leak_guard import forbidden, leaks


def reading(s):
    r = s.read
    return PublicRead(
        question_text=r.question_text or "",
        steps=r.steps,
        issues=r.issues,
        parts=r.parts,
        has_diagram=r.has_diagram,
        legible=r.legible,
        is_maths=r.is_maths,
    ).model_dump()


def marking(s):
    d = s.diagnosis
    belief = d.belief_hypothesis if s.state.level >= 2 and d.verdict == "incorrect" else None
    if belief and leaks(belief, forbidden(s.reference, d, s.state.level)):
        belief = None
    return PublicDiagnosis(
        verdict=d.verdict,
        first_error_step=d.first_error_step if s.state.phase == "tutor" else None,
        sound_steps=d.sound_steps,
        followthrough_steps=d.followthrough_steps,
        belief_hypothesis=belief,
    ).model_dump()


def turn(s, msg, action):
    return PublicTurn(
        message=msg,
        phase=s.state.phase,
        level=s.state.level,
        help_used=s.state.help_used,
        can_reveal=can_reveal(s.state, settings.allow_full_solution),
        action=action,
        highlighted_step=s.diagnosis.first_error_step if s.state.phase == "tutor" else None,
        twins_solved=s.twins_solved,
    ).model_dump()


def public(s):
    return dict(
        session_id=s.id,
        phase=s.state.phase,
        level=s.state.level,
        help_used=s.state.help_used,
        language=s.language,
        images=[f"/api/sessions/{s.id}/images/{i}" for i in range(len(s.images))],
        quality=s.quality,
        read=reading(s) if s.read else None,
        diagnosis=marking(s) if s.diagnosis else None,
        messages=s.messages,
        can_reveal=can_reveal(s.state, settings.allow_full_solution),
        action=s.action,
        twin=s.twin.problem if s.twin and s.state.phase == "twin" else None,
        mastered=s.mastered,
        low_trust=s.state.low_trust,
        twins=s.twins,
        twins_solved=s.twins_solved,
        mode=s.llm.mode,
        solution_used=s.state.max_level_reached == 7,
    )
