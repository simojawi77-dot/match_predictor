"""API-Football fixtures endpoints, separate from Football-Data match IDs."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.services.api_football_service import APIFootballError, get_fixtures

router = APIRouter(prefix="/api/api-football", tags=["api-football"])


@router.get("/fixtures")
def fixtures(day: date | None = Query(default=None, description="Match date YYYY-MM-DD")):
    try:
        return {"provider": "api_football", "date": (day or date.today()).isoformat(),
                "fixtures": get_fixtures(day or date.today())}
    except APIFootballError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
