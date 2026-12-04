"""Separate the model's private working papers from the notebook returned to the learner."""

from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field

Short = Annotated[str, Field(max_length=1000)]
Language = Literal["en", "hi", "hinglish"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Span(Model):
    text: Short
    alternatives: list[Short] = []


class Step(Model):
    id: int
    text: Short
    latex: Short | None = None
    bbox: list[float] | None = None
    image_index: int = 0
    confidence: float = Field(1, ge=0, le=1)
    struck_out: bool = False
    kind: Literal["work", "scratch", "conclusion", "label"] = "work"
    uncertain: list[Span] = []


class PageRegion(Model):
    image_index: int
    bbox: list[float] | None = Field(
        description="Tight [left, top, right, bottom] in 0..1 page coordinates."
    )


class ReadResult(Model):
    is_maths: bool
    legible: bool
    issues: list[Short] = []
    rotation_needed: Literal[0, 90, 180, 270] = 0
    question_text: str | None = Field(None, max_length=5000)
    question_source: Literal["photo", "typed", "missing"] = "photo"
    question_regions: list[PageRegion] = Field(
        default_factory=list, description="Visible question text on each photographed page."
    )
    parts: list[Short] = []
    steps: list[Step] = Field(default_factory=list, max_length=100)
    final_answer_text: Short | None = None
    has_diagram: bool = False
    language: str = "en"
    injection_suspected: bool = False


class RefStep(Model):
    text: Short
    latex: Short | None = None


class Check(Model):
    kind: Literal["equation", "value", "system"]
    lhs: Short = ""
    rhs: Short = "0"
    var: Short = "x"
    expr: Short = ""
    eqs: list[Short] = []
    vars: list[Short] = []


class Reference(Model):
    well_posed: bool = True
    issues: list[Short] = []
    topic: Short
    answer_type: Literal["roots", "numeric", "expression", "statement", "proof", "construction", "other"]
    answers: list[Short] = Field(max_length=25)
    steps: list[RefStep]
    alt_methods: list[Short] = []
    check: Check | None = None
    verified: Literal["sympy", "two_samples", "unverified", "disagree"] = "unverified"


class Additional(Model):
    step: int
    summary: Short


class Diagnosis(Model):
    verdict: Literal["correct", "incorrect", "incomplete", "unclear", "not_assessable"]
    final_answer_correct: bool | None = None
    first_error_step: int | None = None
    error_type: (
        Literal[
            "sign",
            "arithmetic",
            "formula_misuse",
            "algebraic_manipulation",
            "concept_misconception",
            "setup_word_problem",
            "missing_case",
            "misread_question",
            "copying",
            "notation",
            "units",
            "premature_rounding",
            "incomplete",
            "other",
        ]
        | None
    ) = None
    error_class: Literal["slip", "misconception"] | None = None
    belief_hypothesis: Short | None = None
    correct_step_text: Short | None = None
    sound_steps: list[int] = []
    followthrough_steps: list[int] = []
    additional_errors: list[Additional] = []
    prerequisite_concept: Short | None = None
    confidence: float = Field(1, ge=0, le=1)
    clarifying_question: Short | None = None
    alt_valid_method: bool = False


class ReplyAnalysis(Model):
    category: Literal[
        "correct_fix",
        "partial_fix",
        "same_mistake",
        "new_mistake",
        "confused",
        "asks_for_answer",
        "denies_hypothesis",
        "explains_own_thinking",
        "off_topic",
        "emotional",
        "greeting",
        "other",
    ]
    extracted_expression: Short | None = None
    resolves_step: bool = False
    language: Language = "en"
    sentiment: Literal["neutral", "frustrated", "anxious", "discouraged", "positive"] = "neutral"
    injection_suspected: bool = False
    reasoning_sound: bool = True


class ReasonCheck(Model):
    consistent: bool


class Wording(Model):
    message: Short


class Judge(Model):
    reveals: bool


class FollowupReview(Judge):
    repeats_task: bool


class Twin(Model):
    problem: Short
    answers: list[Short]
    check: Check


class Confirm(Model):
    question: str = Field(min_length=1, max_length=5000)
    steps: list[Step] = Field(max_length=100)
    part: Short = ""


class TurnRequest(Model):
    turn_id: str = Field(min_length=1, max_length=100)
    text: str = Field("", max_length=32000)
    image: str | None = Field(None, max_length=14500000)
    twin_round: Literal[1, 2] | None = None
    confirm: bool = False


class LangRequest(Model):
    language: Language


class MistakeLocation(PageRegion):
    step_id: int


class PublicRead(Model):
    question_text: str
    steps: list[Step]
    issues: list[str]
    parts: list[str]
    has_diagram: bool
    legible: bool
    is_maths: bool


class PublicDiagnosis(Model):
    verdict: str
    sound_steps: list[int]
    followthrough_steps: list[int]
    first_error_step: int | None
    belief_hypothesis: str | None = None


class PublicTurn(Model):
    message: str
    phase: str
    level: int
    help_used: int
    can_reveal: bool = False
    action: str = ""
    highlighted_step: int | None = None
    twins_solved: int = 0
