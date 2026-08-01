"""Stage 7 — External conditions analysis.

Weather, crowd, travel, stadium and referee are estimated. Real weather
data would require a weather API key; we provide sensible defaults and a
clean extension point for a real provider.
"""
from __future__ import annotations

from typing import Any

from app.models.schemas import ConditionsAnalysis, WeatherInfo
from app.services.data_collector import MatchRawData

# Extension point: inject a real weather provider here.
def get_weather(match: dict[str, Any]) -> WeatherInfo | None:
    """Return weather info for the match venue.

    Stub — override with a real weather API client when a key is available.
    """
    return WeatherInfo(
        temperature=None,
        condition="غير معروف",
        wind=None,
    )


def _attendance_estimate(raw: MatchRawData) -> int | None:
    """Estimate attendance based on team strength and competition."""
    home_played = raw.home.played or 0
    away_played = raw.away.played or 0
    if home_played == 0 and away_played == 0:
        return None
    base = 30000
    top_flight = "league" in (raw.competition or "").lower()
    if top_flight:
        base = 45000
    if raw.home.position and raw.home.position <= 4:
        base += 10000
    return base


def _referee_name(raw: MatchRawData) -> str | None:
    ref = (raw.match.get("referees") or [])
    if ref:
        return ref[0].get("name")
    return None


def analyze_conditions(raw: MatchRawData) -> ConditionsAnalysis:
    """Build the external conditions analysis for a match."""
    notes: list[str] = []
    home_name = raw.home.name
    away_name = raw.away.name

    # Home advantage note.
    if raw.home.played and (raw.home.wins or 0) > (raw.home.losses or 0):
        notes.append(f"{home_name} قوي على أرضه في المباريات الأخيرة")

    if raw.away.goals_against and raw.away.goals_against >= 2 * (raw.away.played or 1):
        notes.append(f"خط دفاع {away_name} يعاني خارج أرضه")

    # Travel estimate (best effort).
    travel = None
    if raw.away.team_id and raw.away.team_id != raw.home.team_id:
        travel = 250  # heuristic km
        notes.append(f"{away_name} سيسافر مسافة تقديرية {travel} كم تقريباً")

    weather = get_weather(raw.match)

    return ConditionsAnalysis(
        weather=weather,
        attendance=_attendance_estimate(raw),
        travel_distance=travel,
        referee=_referee_name(raw),
        notes=notes,
    )

