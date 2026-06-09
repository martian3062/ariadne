import sys
import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.session import init_db
from app.api.webhooks.whatsapp import router as whatsapp_router
from app.api.chat import router as chat_router

log = structlog.get_logger()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("ariadne_starting", env=settings.app_env)
    try:
        await init_db()
        log.info("db_connected")
    except Exception as e:
        log.warning("db_unavailable_starting_without_db", error=str(e))
    yield
    log.info("ariadne_shutdown")


app = FastAPI(
    title="ARIADNE — Road Safety AI",
    description="Unified multilingual road safety & emergency AI platform — chat, vision, and swarm agents",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core Chatbot & WhatsApp routers (formerly NYAYA-RAKSHAK)
app.include_router(whatsapp_router, prefix="/webhook", tags=["webhooks"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])

# Conditionally mount Flipkart Grid Ariadne (drishti, pravaha) traffic intelligence routes
try:
    from ariadne.api.drishti_api import router as drishti_router
    from ariadne.api.pravaha_api import router as pravaha_router
    app.include_router(drishti_router)
    app.include_router(pravaha_router)
    log.info("ariadne_traffic_intelligence_routes_mounted")
except ImportError as e:
    log.warning("ariadne_traffic_intelligence_routes_skipped", reason=str(e))

# Conditionally mount NextGenHacks Eraya (incident swarm) safety swarm routes
try:
    from eraya.app import router as eraya_router
    app.include_router(eraya_router)
    log.info("eraya_safety_swarm_routes_mounted")
except ImportError as e:
    log.warning("eraya_safety_swarm_routes_skipped", reason=str(e))


@app.get("/health")
async def health():
    modules_loaded = {
        "chatbot": True,
        "traffic_intelligence": "ariadne.api.drishti_api" in sys.modules,
        "safety_swarm": "eraya.app" in sys.modules,
    }
    return {
        "status": "ok",
        "service": "ariadne",
        "modules": modules_loaded
    }
