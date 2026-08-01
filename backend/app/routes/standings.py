"""Standings endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.services.football_service import FootballDataError, get_standings

router = APIRouter(prefix="/api/standings", tags=["standings"])


@router.get("/{competition_code}")
def standings(competition_code: str):
    """Return the league table for a competition."""
    try:
        return get_standings(competition_code.upper())
    except FootballDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

