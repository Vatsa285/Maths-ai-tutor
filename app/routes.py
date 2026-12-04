"""Orchestrate the notebook stages and commit a turn only after it succeeds."""

import asyncio
import base64
import copy
import json
from contextlib import asynccontextmanager
from dataclasses import fields
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse, Response
from starlette.formparsers import MultiPartParser
from app.catalog import source, practice_for_confirmed_question
from app.config import settings
from app.errors import Problem
from app.imaging import prepare
from app.llm.base import Client
from app.llm.cache import Cache
from app.config import ROOT
from app.pipeline.read import read_notebook, tidy, valid_box
from app.pipeline.solve import solve
from app.pipeline.turn import begin, reply, append
from app.pipeline.twin import make_twin
from app.phrases import phrase
from app.policy import can_reveal
from app.redact import public, reading, marking
from app.schemas import Confirm, TurnRequest, LangRequest, MistakeLocation
from app.session import Session, store

router = APIRouter()
# Keep uploads in memory even when one invalid file consumes the entire multipart request budget.
MultiPartParser.spool_max_size = (settings.max_images * settings.max_upload_mb + 1) * 1024**2


def require(ok, message="Continue from the current notebook screen."):
    if not ok:
        raise Problem("phase", message, 409)


@asynccontextmanager
async def transaction(key):
    s = store.get(key)
    async with s.lock:
        require(store.get(key) is s)
        work = copy.copy(s)
        for name in (
            "quality",
            "read",
            "reference",
            "diagnosis",
            "state",
            "messages",
            "redo_steps",
            "corrections",
            "receipts",
            "twin",
            "events",
        ):
            setattr(work, name, copy.deepcopy(getattr(s, name)))
        work.images = list(s.images)
        yield work
        for f in fields(s):
            if f.name not in ("lock", "touched"):
                setattr(s, f.name, getattr(work, f.name))


@router.post("/api/sessions")
async def create(request: Request):
    async with request.form(max_files=settings.max_images, max_fields=8, max_part_size=32768) as form:
        language = form.get("language", "en")
        q, steps, sample = (form.get(k, "") for k in ("typed_question", "typed_steps", "sample"))
        if (
            not all(isinstance(v, str) for v in (q, steps, sample, language))
            or language not in ("en", "hi", "hinglish")
            or len(q) > 5000
            or len(steps) > 20000
            or len(steps.splitlines()) > 100
            or any(len(v) > 1000 for v in steps.splitlines())
        ):
            raise Problem("input", "Shorten the question or split the work into shorter lines.")
        s = Session(language=language, typed_question=q, typed_steps=steps, sample=sample)
        blobs = []
        if sample:
            data, s.pack = source(sample)
            blobs = [data]
            s.llm = Client(replay=True)
            if not s.pack:
                recording = ROOT / "demo_cache/recordings" / sample
                s.llm.cache = Cache(recording)
                s.llm.exact_dialogue = True
                s.llm.legacy_dialogue = (
                    json.loads((recording / "index.json").read_text("utf-8")).get("dialogue_version", 1) < 2
                )
        else:
            uploads = form.getlist("images") + form.getlist("images[]")
            if len(uploads) > settings.max_images:
                raise Problem("count", "Choose up to three notebook photos.")
            for upload in uploads:
                if not hasattr(upload, "read"):
                    raise Problem("format", "Choose an image file.", 415)
                blobs.append(await upload.read(settings.max_upload_mb * 1024**2 + 1))
            if settings.setup_error:
                raise Problem("not_ready", settings.setup_error, 503)
        if not (blobs or q.strip() or steps.strip()):
            raise Problem("empty", "Add a photo or type a question first.", 400)
        for data in blobs:
            out, flags = await asyncio.to_thread(prepare, data, settings.max_upload_mb)
            s.images.append(out)
            s.quality.append(flags)
        return {"session_id": store.add(s).id, "quality": s.quality}


def event(name, data):
    return "event: " + name + "\ndata: " + json.dumps(data, ensure_ascii=False) + "\n\n"


def stream(iterator):
    async def run():
        try:
            async for value in iterator:
                yield value
        except Problem as e:
            yield event("error", e.error)
        except Exception:
            yield event(
                "error",
                {
                    "code": "retry",
                    "message_key": "retry",
                    "message": "That check could not finish. Your notebook is here. Try again.",
                },
            )

    return StreamingResponse(
        run(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


def observe(task):
    if not task.cancelled():
        task.exception()


@router.post("/api/sessions/{key}/read")
async def read(key: str):
    store.get(key)

    async def process():
        async with transaction(key) as s:
            if not s.read:
                yield event("stage", "read")
                try:
                    async with asyncio.timeout(settings.llm_timeout_s):
                        s.read = await read_notebook(s.llm, s.images, s.typed_question, s.typed_steps)
                except TimeoutError:
                    raise Problem(
                        "provider_timeout",
                        "Reading timed out. Your notebook is saved here. Please retry.",
                        503,
                    ) from None
                s.state.phase = "confirm"
                if s.read.question_text and s.read.is_maths and s.read.legible:
                    s.pending_question = s.read.question_text
                    s.pending_solve = asyncio.create_task(solve(s.llm, s.pending_question))
                    s.pending_solve.add_done_callback(observe)
            result = reading(s)
        yield event("result", result)

    return stream(process())


@router.post("/api/sessions/{key}/confirm")
async def confirm(key: str, body: Confirm):
    store.get(key)

    async def process():
        async with transaction(key) as s:
            require(s.state.phase == "confirm")
            q = body.question.strip()
            require(bool(q), "Type the question before continuing.")
            if body.part:
                require(body.part in s.read.parts)
                q += "\nFocus only on " + body.part
            s.read.question_text = q
            s.read.steps = [v.model_copy(deep=True) for v in body.steps]
            tidy(s.read, len(s.images))
            # Confirmed text is the learner's reading of the page.
            for step in s.read.steps:
                step.uncertain = []
                step.confidence = 1
            if any(s.quality) and not s.typed_steps:
                for step in s.read.steps:
                    if step.bbox and 0 <= step.image_index < len(s.quality) and s.quality[step.image_index]:
                        step.confidence = min(step.confidence, 0.79)
            yield event("stage", "solve")
            if (
                s.pending_solve
                and s.pending_question == q
                and not s.pending_solve.cancelled()
                and not (s.pending_solve.done() and s.pending_solve.exception())
            ):
                s.reference = await asyncio.shield(s.pending_solve)
            else:
                if s.pending_solve and not s.pending_solve.done():
                    s.pending_solve.cancel()
                s.reference = await solve(s.llm, q)
            s.pending_solve = None
            yield event("stage", "diagnose")
            if s.llm.mode == "replay" and not s.pack and not s.llm.exact_dialogue:
                s.pack = practice_for_confirmed_question(q)
            first = await begin(s)
            result = {"diagnosis": marking(s), "turn": first}
        yield event("result", result)

    return stream(process())


async def photo_lines(s, encoded):
    try:
        data = base64.b64decode(encoded.split(",")[-1], validate=True)
    except ValueError:
        raise Problem("format", "Please attach a notebook photo.", 415) from None
    photo, _ = await asyncio.to_thread(prepare, data, settings.max_upload_mb)
    r = await read_notebook(s.llm, [photo])
    if not r.legible or not r.is_maths or not r.steps:
        raise Problem("illegible", "Please type the new line or try a clearer photo.")
    return "\n".join(step.text for step in r.steps)


@router.post("/api/sessions/{key}/photo-reply")
async def transcribe_reply(key: str, body: TurnRequest):
    async with transaction(key) as s:
        require(bool(body.image))
        return {"text": await photo_lines(s, body.image)}


@router.post("/api/sessions/{key}/hint")
@router.post("/api/sessions/{key}/reply")
@router.post("/api/sessions/{key}/reveal")
@router.post("/api/sessions/{key}/twin/answer")
async def respond(key: str, body: TurnRequest, request: Request):
    operation = request.url.path.split(key + "/", 1)[1]
    async with transaction(key) as s:
        if body.turn_id in s.receipts:
            return s.receipts[body.turn_id]
        require(s.diagnosis is not None)
        if operation == "reveal":
            require(
                body.confirm and can_reveal(s.state, settings.allow_full_solution),
                "Try the current step before requesting the full solution.",
            )
            s.state.level = s.state.max_level_reached = 7
            s.state.phase = "redo"
            solution = "\n".join(v.text for v in s.reference.steps)
            result = append(s, solution + "\n\n" + phrase("reveal_retry", s.language), "reveal")
        else:
            if operation == "twin/answer":
                require(s.state.phase == "twin" and body.twin_round in (None, s.twins_solved + 1))
            text = await photo_lines(s, body.image) if body.image else body.text
            result = await reply(s, None if operation == "hint" else text[:2000])
            if len(text) > 2000:
                result["notice"] = "truncated"
        s.receipts[body.turn_id] = result
        return result


@router.post("/api/sessions/{key}/language")
async def language(key: str, body: LangRequest):
    async with transaction(key) as s:
        s.language = body.language
    return {"ok": True}


@router.post("/api/sessions/{key}/twin")
async def twin(key: str):
    async with transaction(key) as s:
        if s.state.phase == "twin":
            return {"problem": s.twin.problem}
        require(s.state.phase == "practice" and not s.mastered)
        return {"problem": await make_twin(s)}


@router.get("/api/sessions/{key}")
async def restore(key: str):
    return public(store.get(key))


@router.post("/api/sessions/{key}/mistake-location")
async def mark_location(key: str, body: MistakeLocation):
    async with transaction(key) as s:
        require(s.state.phase == "tutor" and s.diagnosis and s.diagnosis.first_error_step == body.step_id)
        if not valid_box(body.bbox, body.image_index, len(s.images)):
            raise Problem("input", "Select a tight box around the marked line.")
        step = next(step for step in s.read.steps if step.id == body.step_id)
        step.image_index, step.bbox = body.image_index, body.bbox
    return {"ok": True}


@router.get("/api/sessions/{key}/images/{index}")
async def image(key: str, index: int):
    s = store.get(key)
    if not 0 <= index < len(s.images):
        raise Problem("image", "This page is unavailable.", 404)
    return Response(s.images[index], media_type="image/jpeg")


@router.get("/api/samples/{key}/photo")
async def sample_photo(key: str):
    return Response(source(key)[0], media_type="image/jpeg")


@router.delete("/api/sessions/{key}")
async def wipe(key: str):
    s = store.get(key)
    async with s.lock:
        store.drop(key)
    return {"ok": True}


@router.get("/api/debug/{key}")
async def debug(key: str):
    if not settings.debug_panel:
        raise Problem("missing", "This page is unavailable.", 404)
    s = store.get(key)
    return dict(
        diagnosis=marking(s) if s.diagnosis else None,
        level=s.state.level,
        verified=s.reference.verified if s.reference else None,
        events=s.events,
        metrics=s.llm.metrics,
    )
