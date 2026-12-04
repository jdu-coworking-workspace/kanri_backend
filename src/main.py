from pathlib import Path

# pyrefly: ignore [missing-import]
from fastapi import FastAPI
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
from fastapi.staticfiles import StaticFiles

from src.config import settings
from src.api.v1.router import api_router
from src.utils.s3 import ensure_anonymous_avatar

app = FastAPI(
    title="Cowork Management API",
    description="Backend for managing projects and students",
    version="1.0.0",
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


# Statistics router enabled
app.include_router(api_router, prefix="/api/v1")
