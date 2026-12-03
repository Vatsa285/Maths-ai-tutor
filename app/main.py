"""Serve Kalam's public API and the mobile notebook interface."""
from fastapi import FastAPI
from app.config import settings

app = FastAPI(title="Kalam",docs_url=None,redoc_url=None,openapi_url=None)

@app.get("/api/health")
async def health():
    return {"ok":True}

@app.get("/api/config")
async def config():
    return {"ready":not settings.reason,"reason":settings.reason,"mode":settings.llm_mode,
            "languages":["en","hi","hinglish"],"max_images":settings.max_images,
            "max_upload_mb":settings.max_upload_mb,"allow_full_solution":settings.allow_full_solution,
            "debug_panel":settings.debug_panel,"samples":[]}

