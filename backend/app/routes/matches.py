"""Matches endpoints."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.core.cache import cache
from app.core.http_client import ApiError

from app.models.schemas import Match, MatchListResponse
from app.services import football_service
from app.services.football_service import (
    FootballDataError,
    get_competitions,
    get_matches,
)

router = APIRouter(prefix="/api/matches", tags=["matches"])


def _provider_error(exc: FootballDataError) -> HTTPException:
    """Return helpful, safe diagnostics without leaking upstream bodies or keys."""
    if str(exc) == "football_data_api_key_missing":
        return HTTPException(
            status_code=503,
            detail="مفتاح Football-Data غير مضبوط. ضيف FOOTBALL_API_KEY في .env.",
        )
    cause = exc.__cause__
    if isinstance(cause, ApiError):
        if cause.status_code in (401, 403):
            return HTTPException(
                status_code=503,
                detail="Football-Data رفض المصادقة أو صلاحية البطولة في الخطة المجانية.",
            )
        if cause.status_code == 429:
            return HTTPException(
                status_code=429,
                detail="وصلنا لحد الطلبات المجانية. استعمل الكاش أو رجع بعد تجدد الحصة.",
            )
        if cause.status_code == 503:
            return HTTPException(
                status_code=503,
                detail="مصدر البيانات متوقف مؤقتاً أو Redis غير متاح للحماية من تجاوز الحصة.",
            )
    return HTTPException(
        status_code=502,
        detail="تعذر جلب البيانات من Football-Data. تحقق من الاتصال وتغطية البطولة.",
    )


@router.get("/data-status")
def data_status():
    """Local configuration check; never contacts providers or exposes API keys."""
    settings = get_settings()
    key = settings.football_api_key.strip()
    configured = bool(key and key != "your_football_data_key")
    return {
        "football_data": {
            "key_configured": configured,
            "provider": "football-data.org",
        },
        "redis": {
            "available": cache.available,
            "provider_requests_need_redis": bool(
                getattr(football_service._client, "_provider_budget", None)
            ),
        },
        "note": "هذا فحص إعدادات محلي ولا يرسل أي طلب لخدمات كرة القدم.",
    }


@router.get("", response_model=MatchListResponse)
def list_matches(
    date_from: Optional[date] = Query(None, description="بداية الفترة (YYYY-MM-DD)"),
    date_to: Optional[date] = Query(None, description="نهاية الفترة (YYYY-MM-DD)"),
    competition: Optional[str] = Query(None, description="كود البطولة مثل PL"),
    status: Optional[str] = Query(None, description="حالة المباراة مثل SCHEDULED"),
    upcoming: bool = Query(True, description="إرجاع المباريات القادمة فقط"),
) -> MatchListResponse:
    """Fetch one bounded window and honor status/competition filters.

    Scheduled fixtures are often TIMED rather than SCHEDULED at the provider.
    Fetch a date range once and filter these two statuses locally.
    """
    selected = status.strip().upper() if status is not None else (
        "SCHEDULED" if upcoming else ""
    )
    if date_from is None and date_to is None:
        today = date.today()
        if selected in ("SCHEDULED", "TIMED"):
            date_from, date_to = today, today + timedelta(days=7)
        elif selected == "FINISHED":
            date_from, date_to = today - timedelta(days=7), today
        else:
            date_from, date_to = today - timedelta(days=7), today + timedelta(days=7)
    elif date_from is None:
        date_from = date_to - timedelta(days=7)
    elif date_to is None:
        date_to = date_from + timedelta(days=7)

    if date_to < date_from:
        raise HTTPException(status_code=422, detail="date_to خاصها تكون بعد date_from")

    # The upstream SCHEDULED filter omits TIMED fixtures; avoid it while
    # preserving one upstream request and zero additional quota spending.
    provider_status = None if selected in ("", "SCHEDULED") else selected
    try:
        raw_matches = get_matches(
            date_from=date_from,
            date_to=date_to,
            competition=competition,
            status=provider_status,
        )
    except FootballDataError as exc:
        raise _provider_error(exc) from exc

    if selected == "SCHEDULED":
        raw_matches = [
            match for match in raw_matches
            if match.get("status") in ("SCHEDULED", "TIMED")
        ]
    elif selected:
        raw_matches = [
            match for match in raw_matches if match.get("status") == selected
        ]
    matches = [
        _to_match(m) for m in raw_matches
        if isinstance(m, dict) and isinstance(m.get("id"), int)
    ]
    return MatchListResponse(count=len(matches), matches=matches)


@router.get("/competitions")
def competitions():
    """List available competitions."""
    try:
        return get_competitions()
    except FootballDataError as exc:
        raise _provider_error(exc) from exc


def _to_match(raw: dict) -> Match:
    """Map a Football-Data match dict to the Match schema."""
    home = raw.get("homeTeam") or {}
    away = raw.get("awayTeam") or {}
    competition = raw.get("competition") or {}
    season = raw.get("season") or {}
    score = raw.get("score") or {}
    def team_info(team: dict) -> dict | None:
        name = team.get("name") or team.get("shortName") or team.get("tla")
        if not name:
            return None
        return {
            "id": team.get("id"),
            "name": name,
            "short_name": team.get("shortName") or team.get("tla"),
            "tla": team.get("tla"),
            "crest": team.get("crest"),
        }

    return Match(
        id=raw.get("id"),
        competition=competition.get("name"),
        competition_code=competition.get("code"),
        season=season.get("startDate", ""),
        utc_date=raw.get("utcDate"),
        status=raw.get("status"),
        matchday=raw.get("matchday"),
        stage=raw.get("stage"),
        home_team=team_info(home),
        away_team=team_info(away),
        score={
            "winner": score.get("winner"),
            "duration": score.get("duration"),
            "full_time": score.get("fullTime"),
            "half_time": score.get("halfTime"),
        },
    )

