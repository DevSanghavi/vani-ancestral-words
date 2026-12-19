"""FastAPI application — VANI backend."""
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.database import db, init_db
from app.routers import admin, auth, collections, feed, social, words

config.DATA_DIR.mkdir(parents=True, exist_ok=True)
config.AVATARS_DIR.mkdir(parents=True, exist_ok=True)
init_db()

app = FastAPI(title="VANI — Voices of the Ancestors", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth.router, words.router, social.router, feed.router,
                collections.router, admin.router):
    app.include_router(router)


def _safe(path: str) -> Path:
    return Path(path).name


@app.get("/avatars/{filename}")
def avatar(filename: str):
    p = config.AVATARS_DIR / _safe(filename)
    if not p.is_file():
        return FileResponse(config.STATIC_DIR / "assets" / "avatar-placeholder.svg")
    return FileResponse(p)


@app.get("/assets/{filename}")
def asset(filename: str):
    return FileResponse(config.ASSETS_DIR / _safe(filename))


@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


if config.STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=config.STATIC_DIR, html=True), name="static")


@app.on_event("startup")
async def _startup():
    init_db()
    if sys.stderr:
        print(f"VANI ready → http://127.0.0.1:{config.PORT}   data: {config.DATA_DIR}", flush=True)