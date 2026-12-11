"""Match Predictor API — entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import analysis, matches, ms_brain, standings, teams

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup (lazy — safe without SQLAlchemy)."""
    try:
        from app.database.session import init_db

        init_db()
    except Exception:  # pragma: no cover - DB may be unavailable in tests
        pass
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "منصة تحليل مباريات كرة القدم والتنبؤ بنتائجها — "
        "تحليل شامل في 10 مراحل مع تقرير مفصل."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(matches.router)
app.include_router(analysis.router)
app.include_router(ms_brain.router)
app.include_router(teams.router)
app.include_router(standings.router)


@app.get("/")
def home():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "endpoints": [
            "GET /api/matches",
            "GET /api/matches/competitions",
            "GET /api/analysis/{match_id}",
            "POST /api/ai/predict",
            "GET /api/ai/capabilities",
            "GET /api/teams/{team_id}",
            "GET /api/standings/{competition_code}",
        ],
    }


@app.get("/health")
def health():
    """Liveness/readiness probe for Docker."""
    from app.core.cache import cache

    return {
        "status": "ok",
        "cache": "redis" if cache.available else "memory",
        "version": settings.app_version,
    }

