"""Serve AnkhaBodha's public API and the mobile notebook interface."""

from fastapi import FastAPI
from app.config import settings
from app.catalog import catalog
from app.routes import router
from app.errors import Problem
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.config import ROOT
import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from app.session import store
from app.security import BoundRequests


@asynccontextmanager
async def lifespan(app):
    async def sweep():
        while True:
            await asyncio.sleep(30)
            store.sweep()

    task = asyncio.create_task(sweep())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="AnkhaBodha", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(BoundRequests)
app.include_router(router)


@app.exception_handler(Problem)
async def problem(request, err):
    return JSONResponse({"error": err.error}, status_code=err.status)


@app.exception_handler(RequestValidationError)
async def invalid(request, err):
    return await problem(request, Problem("input", "Check the fields and try again.", 422))


@app.exception_handler(HTTPException)
async def http_failure(request, err):
    return await problem(
        request, Problem("request", "Check the page or upload, then try again.", err.status_code)
    )


@app.exception_handler(Exception)
async def unexpected(request, err):
    return await problem(request, Problem("retry", "The tutor could not finish. Please retry.", 503))


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/api/config")
async def config():
    return {
        "ready": not settings.reason,
        "reason": settings.reason,
        "mode": settings.llm_mode,
        "languages": ["en", "hi", "hinglish"],
        "max_images": settings.max_images,
        "max_upload_mb": settings.max_upload_mb,
        "read_timeout_s": settings.llm_timeout_s,
        "allow_full_solution": settings.allow_full_solution,
        "debug_panel": settings.debug_panel,
        "samples": catalog(),
    }


app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="notebook")
