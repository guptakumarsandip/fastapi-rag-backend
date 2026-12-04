from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.routes import router
from app.core.config import get_settings
from app.db.session import init_db

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v1")

@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
