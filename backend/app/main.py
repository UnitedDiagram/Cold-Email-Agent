from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.router import api_router
from app.db.session import engine
from app.db.base import Base
# Import all models so Alembic/SQLAlchemy sees them
from app.db.models import (  # noqa: F401
    Tenant, User, Report, ReportSection, Citation, Annotation, PipelineEvent
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("EquiBot starting up", debug=settings.DEBUG)
    # In development, auto-create tables. In production, use Alembic migrations.
    if settings.DEBUG:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    yield
    logger.info("EquiBot shutting down")
    await engine.dispose()


app = FastAPI(
    title="EquiBot",
    description="AI-powered institutional equity research platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "equibot-backend"}
