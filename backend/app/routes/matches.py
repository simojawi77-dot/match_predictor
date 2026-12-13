"""Matches endpoint with a quota-conscious API-Football fallback."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.models.schemas import Match, MatchListResponse
from app.services.api_football_service import APIFootballError, get_fixtures_between
from app.services.football_service import (
    FootballDataError,
    get_competitions,
    get_matches,
)

router = APIRouter(prefix="/api/matches", tags=["matches"])


def _default_window(status: Optional[str], upcoming: bool) -> tuple[date, date]:
    """Keep implicit match listings small and meaningful on both providers."""
    today = date.today()
    if status == "FINISHED":
        return today - timedelta(days=6), today
    if status == "SCHEDULED" or (upcoming and status is None):
        return today, today + timedelta(days=6)
    return today - timedelta(days=3), today + timedelta(days=3)


@router.get("", response_model=MatchListResponse)
def list_matches(
    date_from: Optional[date] = Query(None, description="بداية الفترة (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="نهاية الفترة (YYYY-MM-DD)"),
    competition: Optional[str] = Query(None, description="كود البطولة مثل PL"),
    status: Optional[str] = Query(None, description="حالة المباراة مثل SCHEDULED"),
    upcoming: bool = Query(True, description="إرجاع المباريات القادمة فقط"),
) -> MatchListResponse:
    """Use Football-Data.org when available; fail over to API-Football.

    Provider IDs remain distinct: API-Football fixtures cannot be sent to
    /api/analysis/{match_id} until that analysis collector supports them.
    """
    settings = get_settings()
    start, end = _default_window(status, upcoming)
    start = date_from or start
    end = date_to or end
    if end < start:
        raise HTTPException(status_code=422, detail="date_to must not precede date_from")

    if settings.football_api_key:
        try:
            raw_matches = get_matches(
                date_from=start,
                date_to=end,
                competition=competition,
                status=status or None,
            )
            matches = [_to_match(m) for m in raw_matches]
            return MatchListResponse(count=len(matches), matches=matches, provider="football_data")
        except FootballDataError:
            if not settings.api_football_key:
                raise HTTPException(
                    status_code=502,
                    detail="Football-Data.org failed. Check FOOTBALL_API_KEY and API limits; no backup provider configured.",
                )

    if not settings.api_football_key:
        raise HTTPException(
            status_code=503,
            detail="No football provider configured. Set API_FOOTBALL_KEY or FOOTBALL_API_KEY in your local .env and restart backend.",
        )
    if competition:
        raise HTTPException(
            status_code=422,
            detail="Competition-code filtering requires Football-Data.org; API-Football fallback does not support these codes.",
        )

    try:
        raw_fixtures = get_fixtures_between(start, end)
    except APIFootballError as exc:
        raise HTTPException(status_code=502, detail=f"API-Football unavailable: {exc}") from exc

    matches = []
    for fixture in raw_fixtures:
        match = _to_api_football_match(fixture)
        if match is None:
            continue
        if status and match.status != status:
            continue
        matches.append(match)
    return MatchListResponse(count=len(matches), matches=matches, provider="api_football")


@router.get("/competitions")
def competitions():
    """List competitions from Football-Data.org (requires its own API key)."""
    if not get_settings().football_api_key:
        raise HTTPException(
            status_code=503,
            detail="Competition listing requires FOOTBALL_API_KEY for Football-Data.org",
        )
    try:
        return get_competitions()
    except FootballDataError as exc:
        raise HTTPException(status_code=502, detail="Football-Data.org competitions unavailable") from exc


def _to_api_football_match(raw: dict) -> Optional[Match]:
    fixture_id = raw.get("provider_fixture_id")
    if not isinstance(fixture_id, int):
        return None
    home, away = raw.get("home") or {}, raw.get("away") or {}
    state = raw.get("status") or ""
    if state in ("NS", "TBD"):
        status = "SCHEDULED"
    elif state in ("FT", "AET", "PEN"):
        status = "FINISHED"
    elif state in ("PST", "CANC", "ABD", "AWD", "WO"):
        status = "POSTPONED" if state == "PST" else "CANCELLED"
    else:
        status = "IN_PLAY"
    return Match(
        id=fixture_id,
        provider="api_football",
        competition=(raw.get("league") or {}).get("name"),
        utc_date=raw.get("date"),
        status=status,
        home_team={"id": home.get("id"), "name": home.get("name") or "غير معروف"},
        away_team={"id": away.get("id"), "name": away.get("name") or "غير معروف"},
        score={
            "full_time": raw.get("goals"),
            "half_time": raw.get("half_time"),
        },
    )


def _to_match(raw: dict) -> Match:
    """Map a Football-Data match dict to the Match schema."""
    home = raw.get("homeTeam") or {}
    away = raw.get("awayTeam") or {}
    competition = raw.get("competition") or {}
    season = raw.get("season") or {}
    score = raw.get("score") or {}
    return Match(
        id=raw.get("id"),
        provider="football_data",
        competition=competition.get("name"),
        competition_code=competition.get("code"),
        season=season.get("startDate", ""),
        utc_date=raw.get("utcDate"),
        status=raw.get("status"),
        matchday=raw.get("matchday"),
        stage=raw.get("stage"),
        home_team={
            "id": home.get("id"),
            "name": home.get("name") or home.get("shortName") or "غير معروف",
            "short_name": home.get("shortName") or home.get("tla"),
            "tla": home.get("tla"),
            "crest": home.get("crest"),
        },
        away_team={
            "id": away.get("id"),
            "name": away.get("name") or away.get("shortName") or "غير معروف",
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
