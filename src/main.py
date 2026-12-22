import logging
from contextlib import asynccontextmanager
from pathlib import Path

# pyrefly: ignore [missing-import]
from fastapi import FastAPI
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
from fastapi.staticfiles import StaticFiles

# pyrefly: ignore [missing-import]
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.config import settings
from src.api.v1.router import api_router
from src.database.session import SessionLocal
from src.services.email_blast_service import auto_blast
from src.utils.s3 import ensure_anonymous_avatar

logger = logging.getLogger(__name__)

# UTC 00:00 = 09:00 JST. Docker konteyner UTC da ishlaydi.
scheduler = AsyncIOScheduler()


def _run_auto_blast(day: int = 1) -> None:
    db = SessionLocal()
    try:
        result = auto_blast(db, day=day)
        logger.info("Auto email blast day=%s complete: %s", day, result)
    except Exception:
        logger.exception("Auto email blast day=%s failed", day)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Har oyning 1-sanasi UTC 00:00 (= JST 09:00): hammaga birinchi eslatma
    scheduler.add_job(
        _run_auto_blast,
        "cron",
        day="1",
        hour=0,
        minute=0,
        misfire_grace_time=3600,
        coalesce=True,
        kwargs={"day": 1},
    )
    # Har oyning 2-sanasi UTC 00:00 (= JST 09:00): hali topshirmagan larga oxirgi ogohlantirish
    scheduler.add_job(
        _run_auto_blast,
        "cron",
        day="2",
        hour=0,
        minute=0,
        misfire_grace_time=3600,
        coalesce=True,
        kwargs={"day": 2},
    )
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="Cowork Management API",
    description="Backend for managing projects and students",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.API_DOCS_ENABLED else None,
    redoc_url="/redoc" if settings.API_DOCS_ENABLED else None,
    openapi_url="/openapi.json" if settings.API_DOCS_ENABLED else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.CORS_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

# Local rejimda: backend/media/ papkasini /media URL orqali serve qilamiz
if settings.S3_MODE == "local":
    MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")

ensure_anonymous_avatar()


@app.get("/")
def root():
    return {"message": "Cowork API is running"}


app.include_router(api_router, prefix="/api/v1")
