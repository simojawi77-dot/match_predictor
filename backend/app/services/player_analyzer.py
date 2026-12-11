"""Stage 5 — Player condition analysis.

Measures fatigue from minutes played in the last five matches, individual
performance, days of rest and recent injury history.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.models.schemas import PlayerCondition
from app.services.data_collector import TeamRawData

FATIGUE_MINUTES_THRESHOLD = 450  # ~ 5 full matches


def _minutes_last_five(team: TeamRawData) -> int:
    """Approximate total minutes from the last five finished matches.

    Football-Data does not expose per-player minutes, so we fall back to a
    heuristic based on team-level records when player data is unavailable.
    """
    if team.players:
        return _estimate_player_minutes(team.players)
    played = min(team.played or 0, 5)
    return played * 90


def _estimate_player_minutes(players: list[dict[str, Any]]) -> int:
    total = 0
    for player in players[:5]:
        # strMinutes is a TheSportsDB convenience field.
        minutes = player.get("strMinutes") or player.get("minutes")
        try:
            total += int(minutes)
        except (TypeError, ValueError):
            total += 90
    return total


def _days_since_last_match(team: TeamRawData) -> int:
    """Approximate rest days from the most recent finished match."""
    if not team.last_ten:
        return 7
    last = team.last_ten[0]
    utc = last.get("utcDate")
    if not utc:
        return 7
    try:
        match_date = datetime.fromisoformat(utc.replace("Z", "+00:00")).date()
    except ValueError:
        return 7
    return (date.today() - match_date).days


def analyze_players(team: TeamRawData) -> list[PlayerCondition]:
    """Build player condition summaries for a team."""
    results: list[PlayerCondition] = []
    for idx, player in enumerate(team.players[:11]):
        supplied = player.get("minutes_last_5")
        if supplied is None:
            continue
        try:
            minutes = int(supplied)
        except (TypeError, ValueError):
            continue
        if minutes < 0:
            continue
        name = player.get("strPlayer") or player.get("name") or f"لاعب {idx + 1}"
        position = player.get("strPosition") or player.get("position")
        fatigue = min(1.0, minutes / FATIGUE_MINUTES_THRESHOLD)
        performance = 0.5 + (player.get("strWins") or 0) * 0.02

        results.append(
            PlayerCondition(
                name=name,
                position=position,
                minutes_last_5=minutes,
                fatigue=round(fatigue, 3),
                days_rest=max(0, _days_since_last_match(team)),
                performance=round(min(1.0, performance), 3),
            )
        )
    return results


def team_fatigue_score(team: TeamRawData) -> float:
    """Average fatigue across the squad in [0, 1]."""
    conditions = analyze_players(team)
    if not conditions:
        # No actual player workload data means unknown, never a penalty.
        return 0.0
    return round(sum(c.fatigue for c in conditions) / len(conditions), 3)

