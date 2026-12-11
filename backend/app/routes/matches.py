"""Matches endpoints."""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import Match, MatchListResponse
from app.services.football_service import (
    FootballDataError,
    get_competitions,
    get_matches,
    get_upcoming_matches,
)

router = APIRouter(prefix="/api/matches", tags=["matches"])


@router.get("", response_model=MatchListResponse)
def list_matches(
    date_from: Optional[date] = Query(None, description="بداية الفترة (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="نهاية الفترة (YYYY-MM-DD)"),
    competition: Optional[str] = Query(None, description="كود البطولة مثل PL"),
    status: Optional[str] = Query(None, description="حالة المباراة مثل SCHEDULED"),
    upcoming: bool = Query(True, description="إرجاع المباريات القادمة فقط"),
) -> MatchListResponse:
    """List matches, optionally filtered."""
    try:
        if upcoming and not date_from and not date_to and not status and not competition:
            raw_matches = get_upcoming_matches(days=7)
        else:
            raw_matches = get_matches(
                date_from=date_from, date_to=date_to, competition=competition, status=status
            )
    except FootballDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    matches = [_to_match(m) for m in raw_matches]
    return MatchListResponse(count=len(matches), matches=matches)


@router.get("/competitions")
def competitions():
    """List available competitions."""
    try:
        return get_competitions()
    except FootballDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _to_match(raw: dict) -> Match:
    """Map a Football-Data match dict to the Match schema."""
    home = raw.get("homeTeam") or {}
    away = raw.get("awayTeam") or {}
    competition = raw.get("competition") or {}
    season = raw.get("season") or {}
    score = raw.get("score") or {}
    return Match(
        id=raw.get("id"),
        competition=competition.get("name"),
        competition_code=competition.get("code"),
        season=season.get("startDate", ""),
        utc_date=raw.get("utcDate"),
        status=raw.get("status"),
        matchday=raw.get("matchday"),
        stage=raw.get("stage"),
        home_team={
            "id": home.get("id"),
            "name": home.get("name") or home.get("shortName"),
            "short_name": home.get("shortName") or home.get("tla"),
            "tla": home.get("tla"),
            "crest": home.get("crest"),
        },
        away_team={
            "id": away.get("id"),
            "name": away.get("name") or away.get("shortName"),
            "short_name": away.get("shortName") or away.get("tla"),
            "tla": away.get("tla"),
            "crest": away.get("crest"),
        },
        score={
            "winner": score.get("winner"),
            "duration": score.get("duration"),
            "full_time": score.get("fullTime"),
            "half_time": score.get("halfTime"),
        },
    )

