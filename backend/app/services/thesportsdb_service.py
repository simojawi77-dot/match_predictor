"""TheSportsDB API client (team info, players, injuries, events)."""
from __future__ import annotations

from typing import Any

from app.config import get_settings
from app.core.http_client import ApiError, HttpClient

_settings = get_settings()

_client = HttpClient(
    base_url=(
        f"{_settings.the_sports_db_base_url}/{_settings.the_sports_db_api_key}"
    ),
    timeout=10,
)


class TheSportsDBError(Exception):
    """Raised when TheSportsDB cannot be reached."""


def _get(path: str, params: dict[str, Any] | None = None) -> Any:
    try:
        return _client.get(path, params=params, use_cache=True)
    except ApiError as exc:
        raise TheSportsDBError(str(exc)) from exc


def search_team(team_name: str) -> dict[str, Any] | None:
    """Search for a team by name."""
    data = _get("searchteams.php", {"t": team_name})
    teams = data.get("teams") or []
    return teams[0] if teams else None


def get_team_players(team_name: str) -> list[dict[str, Any]]:
    """Fetch the player list for a team."""
    team = search_team(team_name)
    if not team or not team.get("idTeam"):
        return []
    data = _get("lookup_all_players.php", {"id": team["idTeam"]})
    return data.get("player") or []


def get_player_injuries(team_name: str) -> list[dict[str, Any]]:
    """Fetch the current injury list for a team."""
    # No documented free v1 injury-by-team endpoint. Empty means unavailable,
    # NOT that a team has no injuries; consumers must not infer fitness.
    return []


def get_last_events(team_name: str) -> list[dict[str, Any]]:
    """Fetch the latest events (matches) for a team."""
    team = search_team(team_name)
    if not team or not team.get("idTeam"):
        return []
    data = _get("eventslast.php", {"id": team["idTeam"]})
    return data.get("results") or []


def get_next_events(team_name: str) -> list[dict[str, Any]]:
    """Fetch upcoming events for a team."""
    team = search_team(team_name)
    if not team or not team.get("idTeam"):
        return []
    data = _get("eventsnext.php", {"id": team["idTeam"]})
    return data.get("events") or []

