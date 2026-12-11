"""Stage 1 — Collect raw data about a match from all sources."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from app.services import football_service, thesportsdb_service


@dataclass
class TeamRawData:
    """Raw collected data for one team involved in a match."""

    team_id: Optional[int] = None
    name: str = ""
    short_name: Optional[str] = None
    crest: Optional[str] = None
    position: Optional[int] = None
    points: Optional[int] = None
    played: Optional[int] = None
    wins: Optional[int] = None
    draws: Optional[int] = None
    losses: Optional[int] = None
    goals_for: Optional[int] = None
    goals_against: Optional[int] = None
    goal_difference: Optional[int] = None
    last_ten: list[dict[str, Any]] = field(default_factory=list)
    injuries: list[dict[str, Any]] = field(default_factory=list)
    players: list[dict[str, Any]] = field(default_factory=list)
    info: dict[str, Any] = field(default_factory=dict)
    data_errors: list[str] = field(default_factory=list)


@dataclass
class MatchRawData:
    """All raw data collected for the analysis of a single match."""

    match: dict[str, Any] = field(default_factory=dict)
    competition: str = ""
    season: str = ""
    utc_date: Optional[datetime] = None
    matchday: Optional[int] = None
    home: TeamRawData = field(default_factory=TeamRawData)
    away: TeamRawData = field(default_factory=TeamRawData)
    news: list[dict[str, Any]] = field(default_factory=list)
    data_errors: list[str] = field(default_factory=list)


def _extract_team_ref(match: dict[str, Any], side: str) -> dict[str, Any]:
    team = (match.get("homeTeam") or {}) if side == "home" else (match.get("awayTeam") or {})
    return team


def _compute_team_record(matches: list[dict[str, Any]], team_id: int) -> dict[str, int]:
    """Aggregate W/D/L, goals for/against from finished matches."""
    record = {"wins": 0, "draws": 0, "losses": 0, "goals_for": 0, "goals_against": 0}
    for m in matches:
        status = m.get("status") or m.get("statusCode") or "FINISHED"
        if status.upper() != "FINISHED":
            continue
        score = m.get("score", {}).get("fullTime") or {}
        home_goals = score.get("home")
        away_goals = score.get("away")
        if home_goals is None or away_goals is None:
            continue
        is_home = (m.get("homeTeam") or {}).get("id") == team_id
        if is_home:
            gf, ga = home_goals, away_goals
        else:
            gf, ga = away_goals, home_goals
        record["goals_for"] += gf
        record["goals_against"] += ga
        if gf > ga:
            record["wins"] += 1
        elif gf == ga:
            record["draws"] += 1
        else:
            record["losses"] += 1
    return record


def _find_team_in_standings(matches: list[dict[str, Any]], team_id: int) -> Optional[dict[str, Any]]:
    """Best-effort lookup of standings for a team.

    Works by using the competition from the match and scanning each table
    returned by the standings endpoint.
    """
    try:
        for m in matches:
            comp_code = (m.get("competition") or {}).get("code")
            if not comp_code:
                continue
            table = football_service.get_standings(comp_code)
            for row in table:
                if (row.get("team") or {}).get("id") == team_id:
                    return row
    except Exception:
        return None
    return None


def collect_match_data(match_id: int) -> MatchRawData:
    """Gather every piece of raw data needed for the analysis pipeline."""
    match = football_service.get_match(match_id)
    if not match:
        raise ValueError(f"Match {match_id} not found")

    home_ref = _extract_team_ref(match, "home")
    away_ref = _extract_team_ref(match, "away")
    home_id = home_ref.get("id")
    away_id = away_ref.get("id")

    competition = (match.get("competition") or {}).get("name", "")
    season = (match.get("season") or {}).get("startDate", "")

    def build_team(side: str, team_id: Optional[int], ref: dict[str, Any]) -> TeamRawData:
        name = ref.get("name") or (ref.get("shortName") or "")
        data = TeamRawData(
            team_id=team_id,
            name=name,
            short_name=ref.get("shortName") or ref.get("tla"),
            crest=ref.get("crest"),
        )
        if team_id:
            try:
                last_ten = football_service.get_team_matches(team_id, limit=10)
                data.last_ten = last_ten
                data.info = football_service.get_team(team_id)
                record = _compute_team_record(last_ten, team_id)
                data.wins = record["wins"]
                data.draws = record["draws"]
                data.losses = record["losses"]
                data.goals_for = record["goals_for"]
                data.goals_against = record["goals_against"]
                data.goal_difference = record["goals_for"] - record["goals_against"]
                data.played = len(last_ten)
            except Exception as exc:
                data.data_errors.append(f"football-data team history/details: {type(exc).__name__}: {exc}")
            # standings lookup (best effort)
            standings_row = _find_team_in_standings([match], team_id)
            if standings_row:
                data.position = standings_row.get("position")
                data.points = standings_row.get("points")
                # Keep last-ten sample count distinct from season league played games.
                data.info["league_played_games"] = standings_row.get("playedGames")
            # TheSportsDB enrichment (best effort)
            try:
                data.injuries = thesportsdb_service.get_player_injuries(name)
            except Exception as exc:
                data.data_errors.append(f"TheSportsDB injuries: {type(exc).__name__}: {exc}")
                data.injuries = []
            try:
                data.players = thesportsdb_service.get_team_players(name)
            except Exception as exc:
                data.data_errors.append(f"TheSportsDB players: {type(exc).__name__}: {exc}")
                data.players = []
        return data

    home_data = build_team("home", home_id, home_ref)
    away_data = build_team("away", away_id, away_ref)

    try:
        news = thesportsdb_service.get_next_events(home_data.name)
        event_errors = []
    except Exception as exc:
        news = []
        event_errors = [f"TheSportsDB events: {type(exc).__name__}: {exc}"]

    return MatchRawData(
        match=match,
        competition=competition,
        season=season,
        utc_date=datetime.fromisoformat(match.get("utcDate", "").replace("Z", "+00:00"))
        if match.get("utcDate")
        else None,
        matchday=match.get("matchday"),
        home=home_data,
        away=away_data,
        news=news,
        data_errors=event_errors + home_data.data_errors + away_data.data_errors,
    )

