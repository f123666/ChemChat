from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.bootstrap import create_tables, ensure_default_user
from app.config import get_settings
from app.database import SessionLocal
from app.routes import auth, chat, files, rag, sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    with SessionLocal() as db:
        ensure_default_user(db)
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    yield


settings = get_settings()
settings.upload_path.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="ChemChat API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(files.router)
app.include_router(chat.router)
app.include_router(rag.router)
app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")
if settings.benchmark_path.exists():
    app.mount("/benchmark-assets", StaticFiles(directory=str(settings.benchmark_path)), name="benchmark-assets")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
