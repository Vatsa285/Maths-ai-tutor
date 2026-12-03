"""Serve Kalam's public API and the mobile notebook interface."""
from fastapi import FastAPI
from app.config import settings
from app.catalog import catalog
from app.routes import router
from app.errors import Problem
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from app.config import ROOT

app = FastAPI(title="Kalam",docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(router)

@app.exception_handler(Problem)
async def problem(request,err):
    return JSONResponse({"error":err.error},status_code=err.status)

@app.get("/api/health")
async def health():
    return {"ok":True}

@app.get("/api/config")
async def config():
    return {"ready":not settings.reason,"reason":settings.reason,"mode":settings.llm_mode,
            "languages":["en","hi","hinglish"],"max_images":settings.max_images,
            "max_upload_mb":settings.max_upload_mb,"allow_full_solution":settings.allow_full_solution,
            "debug_panel":settings.debug_panel,"samples":catalog()}

app.mount("/",StaticFiles(directory=ROOT/"static",html=True),name="notebook")

