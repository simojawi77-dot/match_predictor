"""Stage 1 — Collect raw data about a match from all sources."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.services import football_service


@dataclass
class TeamRawData:
    """Raw collected data for one team involved in a match."""

    team_id: Optional[int] = None
    name: str = ""
    short_name: Optional[str] = None
    crest: Optional[str] = None
    position: Optional[int] = None
    points: Optional[int] = None
    played: Optional[int] = None  # eligible recent-form matches
    season_played: Optional[int] = None  # league appearances, distinct from form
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
    unavailable_data: list[str] = field(default_factory=list)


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


def _prematch_finished_matches(
    matches: list[dict[str, Any]],
    team_id: int,
    target_id: int,
    target_kickoff: datetime | None,
) -> list[dict[str, Any]]:
    """Filter pre-kickoff form locally without spending more provider requests.

    The four-hour buffer is a *proxy* for result availability, not verified
    publication timing. Strict backtests need observed_at timestamps.
    """
    if target_kickoff is None:
        return []
    if target_kickoff.tzinfo is None:
        target_kickoff = target_kickoff.replace(tzinfo=timezone.utc)
    eligible: list[tuple[datetime, dict[str, Any]]] = []
    for match in matches:
        if not isinstance(match, dict):
            continue
        if match.get("id") == target_id or match.get("status") != "FINISHED":
            continue
        utc = match.get("utcDate")
        if not isinstance(utc, str):
            continue
        try:
            kickoff = datetime.fromisoformat(utc.replace("Z", "+00:00"))
        except ValueError:
            continue
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo=timezone.utc)
        if kickoff + timedelta(hours=4) >= target_kickoff:
            continue
        home_id = (match.get("homeTeam") or {}).get("id")
        away_id = (match.get("awayTeam") or {}).get("id")
        if team_id not in (home_id, away_id):
            continue
        goals = (match.get("score") or {}).get("fullTime") or {}
        home_goals, away_goals = goals.get("home"), goals.get("away")
        if not (
            isinstance(home_goals, int) and not isinstance(home_goals, bool)
            and home_goals >= 0
            and isinstance(away_goals, int) and not isinstance(away_goals, bool)
            and away_goals >= 0
        ):
            continue
        eligible.append((kickoff, match))
    eligible.sort(key=lambda pair: pair[0], reverse=True)
    return [match for _, match in eligible[:10]]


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
    scheduled = match.get("utcDate")
    try:
        cutoff = (
            datetime.fromisoformat(scheduled.replace("Z", "+00:00"))
            if isinstance(scheduled, str) else None
        )
    except ValueError:
        cutoff = None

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
                recent = football_service.get_team_matches(team_id, limit=10)
                data.last_ten = _prematch_finished_matches(
                    recent, team_id, match_id, cutoff
                )
                data.info = football_service.get_team(team_id)
                record = _compute_team_record(data.last_ten, team_id)
                data.wins = record["wins"]
                data.draws = record["draws"]
                data.losses = record["losses"]
                data.goals_for = record["goals_for"]
                data.goals_against = record["goals_against"]
                data.goal_difference = record["goals_for"] - record["goals_against"]
                data.played = len(data.last_ten)
            except Exception:
                pass
            # standings lookup (best effort)
            standings_row = _find_team_in_standings([match], team_id)
            if standings_row:
                data.position = standings_row.get("position")
                data.points = standings_row.get("points")
                data.season_played = standings_row.get("playedGames")
            # No automatic premium/undocumented TheSportsDB lookups.
            # Unverified absences must NOT be presented as confirmed absence-free.
            data.unavailable_data.extend([
                "verified_absences_and_returnees",
                "verified_individual_minutes",
                "goal_times_and_substitutions",
                "verified_opponent_tactical_profiles",
            ])
        return data

    home_data = build_team("home", home_id, home_ref)
    away_data = build_team("away", away_id, away_ref)

    # Existing Football-Data match contains the fixture already.
    # Do not send undocumented TheSportsDB eventsnext.php?t= calls.
    news: list[dict[str, Any]] = []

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
    )

