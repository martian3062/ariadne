"""
Ariadne — unified FastAPI application for the Flipkart Grid 2026 event.

Mounts all three module routers on top of the existing NYAYA-RAKSHAK backend.
Run on port 8002 to avoid clash with NYAYA-RAKSHAK (8001).

  uvicorn ariadne.app:app --host 127.0.0.1 --port 8002 --reload
"""
from __future__ import annotations

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ariadne.api.drishti_api import router as drishti_router
from ariadne.api.pravaha_api import router as pravaha_router

log = structlog.get_logger()

app = FastAPI(
    title="Ariadne — Smart Traffic Intelligence",
    description=(
        "DRISHTI (vision) · PRATIKRIYA (enforcement) · PRAVAHA (signal + emissions). "
        "Flipkart Grid 2026 — Team EVOLET."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(drishti_router)
app.include_router(pravaha_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "ariadne"}


@app.on_event("startup")
async def startup():
    log.info("ariadne_startup", port=8002)
