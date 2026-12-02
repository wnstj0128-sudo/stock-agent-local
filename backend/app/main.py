from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.infrastructure.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(); init_db(); app.state.feature_frame = None; app.state.last_collection = None
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
app.include_router(router, prefix="/api/v1")

