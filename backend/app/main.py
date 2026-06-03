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
    log.info("nyaya_rakshak_starting", env=settings.app_env)
    try:
        await init_db()
        log.info("db_connected")
    except Exception as e:
        log.warning("db_unavailable_starting_without_db", error=str(e))
    yield
    log.info("nyaya_rakshak_shutdown")


app = FastAPI(
    title="NYAYA-RAKSHAK",
    description="Unified multilingual road safety AI — emergency + legal",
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

app.include_router(whatsapp_router, prefix="/webhook", tags=["webhooks"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "nyaya-rakshak"}
