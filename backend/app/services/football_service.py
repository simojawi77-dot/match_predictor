"""Football-Data.org API v4 client (matches, standings, teams)."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

from app.config import get_settings
from app.core.cache import cache
from app.core.http_client import ApiError, HttpClient

_settings = get_settings()

_client = HttpClient(
    base_url=_settings.football_api_base_url,
    default_headers={"X-Auth-Token": _settings.football_api_key},
    timeout=12,
)


class FootballDataError(Exception):
    """Raised when the Football-Data API cannot be reached."""


def _checked_get(path: str, **kwargs: Any) -> Any:
    """Reject missing API keys without spending a provider request."""
    key = _settings.football_api_key.strip()
    if not key or key == "your_football_data_key":
        # Previously collected results are free to reuse without a key.
        # Never trigger a fresh provider request without valid configuration.
        cache_key = kwargs.get("cache_key")
        if cache_key and kwargs.get("use_cache", True):
            cached = cache.get(cache_key)
            if cached is not None:
                return cached
        raise FootballDataError("football_data_api_key_missing")
    return _client.get(path, **kwargs)


def get_matches(
    date_from: date | None = None,
    date_to: date | None = None,
    competition: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch upcoming/current matches from Football-Data."""
    params: dict[str, Any] = {}
    if date_from:
        params["dateFrom"] = date_from.isoformat()
    if date_to:
        params["dateTo"] = date_to.isoformat()
    if competition:
        params["competitions"] = competition
    if status:
        params["status"] = status

    try:
        data = _checked_get("matches", params=params, cache_key=f"matches:{params}")
    except ApiError as exc:
        raise FootballDataError(str(exc)) from exc
    return data.get("matches", [])


def get_upcoming_matches(days: int = 7) -> list[dict[str, Any]]:
    """Fetch matches scheduled within the next ``days`` days."""
    today = date.today()
    date_to = today + timedelta(days=days)
    # Do not exclude TIMED fixtures. Same one upstream request.
    return [
        m for m in get_matches(date_from=today, date_to=date_to)
        if m.get("status") in ("SCHEDULED", "TIMED")
    ]


def get_match(match_id: int) -> dict[str, Any]:
    """Fetch a single match by id."""
    try:
        return _checked_get(f"matches/{match_id}", cache_key=f"match:{match_id}")
    except ApiError as exc:
        raise FootballDataError(str(exc)) from exc


def get_standings(competition_code: str = "PL") -> list[dict[str, Any]]:
    """Fetch league standings for a competition."""
    try:
        data = _checked_get(
            f"competitions/{competition_code}/standings",
            cache_key=f"standings:{competition_code}",
        )
    except ApiError as exc:
        raise FootballDataError(str(exc)) from exc
    standings = data.get("standings", [])
    return standings[0].get("table", []) if standings else []


def get_team(team_id: int) -> dict[str, Any]:
    """Fetch detailed team information."""
    try:
        return _checked_get(f"teams/{team_id}", cache_key=f"team:{team_id}")
    except ApiError as exc:
        raise FootballDataError(str(exc)) from exc


def get_team_matches(
    team_id: int,
    limit: int = 10,
    status: str = "FINISHED",
) -> list[dict[str, Any]]:
    """Fetch the last ``limit`` finished matches for a team."""
    try:
        data = _checked_get(
            f"teams/{team_id}/matches",
            params={"status": status, "limit": limit},
            cache_key=f"team_matches:{team_id}:{status}:{limit}",
        )
    except ApiError as exc:
        raise FootballDataError(str(exc)) from exc
    return data.get("matches", [])[:limit]


def get_team_standings(team_id: int) -> Optional[dict[str, Any]]:
    """Find a team's league position by scanning common competitions.

    Returns ``None`` when the team is not found in any scanned league.
    """
    for code in ("PL", "PD", "SA", "BL1", "FL1", "CL"):
        try:
            table = get_standings(code)
        except FootballDataError:
            continue
        for row in table:
            team = row.get("team", {})
            if team.get("id") == team_id:
                return row
    return None


def get_competitions() -> list[dict[str, Any]]:
    """Fetch the list of available competitions."""
    try:
        data = _checked_get("competitions", cache_key="competitions")
    except ApiError as exc:
        raise FootballDataError(str(exc)) from exc
    return data.get("competitions", [])

