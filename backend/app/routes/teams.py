"""Teams endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.provider_errors import football_provider_http_error

from app.services.football_service import FootballDataError, get_team, get_team_matches
from app.services.thesportsdb_service import (
    TheSportsDBError,
    get_player_injuries,
    get_team_players,
)

router = APIRouter(prefix="/api/teams", tags=["teams"])


@router.get("/{team_id}")
def team_detail(team_id: int):
    """Return detailed team information from Football-Data."""
    try:
        return get_team(team_id)
    except FootballDataError as exc:
        raise football_provider_http_error(exc) from exc


@router.get("/{team_id}/matches")
def team_matches(team_id: int, limit: int = 10):
    """Return the last finished matches for a team."""
    try:
        return get_team_matches(team_id, limit=limit)
    except FootballDataError as exc:
        raise football_provider_http_error(exc) from exc


@router.get("/{team_id}/injuries")
def team_injuries(team_id: int):
    """Return injury list from TheSportsDB."""
    try:
        team = get_team(team_id)
        name = (team.get("name") or "").strip()
        injuries = get_player_injuries(name) if name else []
        players = get_team_players(name) if name else []
        return {"team": name, "injuries": injuries, "players_count": len(players)}
    except FootballDataError as exc:
        raise football_provider_http_error(exc) from exc
    except TheSportsDBError as exc:
        raise HTTPException(
            status_code=502,
            detail="تعذر جلب بيانات الإصابات من المصدر المجاني.",
        ) from exc

