"""Stage 3 — Injuries, suspensions and unavailability analysis.

Computes an impact score for every missing player based on position,
severity and role in the team.
"""
from __future__ import annotations

from typing import Any

from app.models.schemas import InjuryItem
from app.services.data_collector import TeamRawData

# Typical weight by player position.
POSITION_IMPACT = {
    "Goalkeeper": 0.25,
    "Defender": 0.35,
    "Midfielder": 0.45,
    "Attacker": 0.5,
    "Forward": 0.5,
    "Striker": 0.5,
    "Winger": 0.45,
}

SEVERITY_IMPACT = {
    "unknown": 0.3,
    "doubtful": 0.3,
    "minor": 0.3,
    "moderate": 0.55,
    "severe": 0.75,
    "out": 0.9,
    "suspended": 0.9,
    "season": 1.0,
}


def _position_weight(position: str | None) -> float:
    if not position:
        return 0.35
    for key, weight in POSITION_IMPACT.items():
        if key.lower() in position.lower():
            return weight
    return 0.35


def _severity_weight(severity: str | None) -> float:
    if not severity:
        return 0.3
    for key, weight in SEVERITY_IMPACT.items():
        if key.lower() in severity.lower():
            return weight
    return 0.3


def analyze_injuries(team: TeamRawData) -> list[InjuryItem]:
    """Convert raw injury records into scored InjuryItems."""
    items: list[InjuryItem] = []
    for raw in team.injuries:
        player = raw.get("player") or raw.get("name") or raw.get("player_name") or "غير معروف"
        injury_type = raw.get("type") or raw.get("reason") or raw.get("injury") or "injury"
        severity = (
            raw.get("severity")
            or raw.get("status")
            or raw.get("badge")
            or "unknown"
        )
        position = raw.get("position") or raw.get("strPosition")
        expected = raw.get("expected_return") or raw.get("returnDate")

        weight = _position_weight(position) * _severity_weight(severity)
        impact = round(weight, 3)

        items.append(
            InjuryItem(
                player=player,
                type=str(injury_type),
                severity=str(severity),
                expected_return=str(expected) if expected else None,
                impact_score=impact,
            )
        )
    return items


def total_injury_penalty(team: TeamRawData) -> float:
    """Aggregate impact of all injuries for a team.

    Used directly by the scoring engine.
    """
    return round(sum(item.impact_score for item in analyze_injuries(team)), 3)

