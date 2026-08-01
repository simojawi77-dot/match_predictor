"""Stage 6 — Coach analysis.

Evaluates playing style, tactical flexibility, performance against big
opponents and home/away records.
"""
from __future__ import annotations

from typing import Any

from app.models.schemas import CoachProfile
from app.services.data_collector import TeamRawData


def _manager_name(team: TeamRawData) -> str:
    info = team.info or {}
    coach = info.get("coach") or info.get("person") or {}
    return coach.get("name") or team.info.get("manager") or "غير معروف"


def _style_from_records(team: TeamRawData) -> str:
    """Infer a rough playing style from goals for/against."""
    gf = team.goals_for or 0
    ga = team.goals_against or 0
    played = team.played or 0
    if played == 0:
        return "متوازن"
    if gf / played >= 2.0:
        return "هجومي"
    if ga / played <= 0.8:
        return "دفاعي منظم"
    return "متوازن"


def _big_match_rating(team: TeamRawData) -> float:
    """Rating against strong opponents based on loss ratio."""
    losses = team.losses or 0
    played = team.played or 0
    if played == 0:
        return 0.5
    return round(0.7 - 0.4 * (losses / played), 3)


def _home_away_rating(team: TeamRawData) -> tuple[float, float]:
    """Estimate home/away ratings from record."""
    wins = team.wins or 0
    draws = team.draws or 0
    played = team.played or 0
    if played == 0:
        return 0.5, 0.5
    points_ratio = (wins * 3 + draws) / (played * 3)
    # Assume some home advantage naturally.
    home = round(min(1.0, points_ratio + 0.05), 3)
    away = round(max(0.0, points_ratio - 0.05), 3)
    return home, away


def analyze_coach(team: TeamRawData) -> CoachProfile:
    """Build a coach profile for a team."""
    home, away = _home_away_rating(team)
    return CoachProfile(
        name=_manager_name(team),
        style=_style_from_records(team),
        tactical_flexibility=round(min(1.0, (team.played or 0) / 15 + 0.3), 3),
        big_match_rating=_big_match_rating(team),
        home_rating=home,
        away_rating=away,
    )

