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
    # No verified attendance source in the free-provider collection.
    return None


def _referee_name(raw: MatchRawData) -> str | None:
    ref = (raw.match.get("referees") or [])
    if ref:
        return ref[0].get("name")
    return None


def analyze_conditions(raw: MatchRawData) -> ConditionsAnalysis:
    """Build the external conditions analysis for a match."""
    notes: list[str] = [
        "مسافة السفر والحضور والطقس الدقيق غير متاحين من المصادر المجانية الحالية"
    ]
    travel = None

    weather = get_weather(raw.match)

    return ConditionsAnalysis(
        weather=weather,
        attendance=_attendance_estimate(raw),
        travel_distance=travel,
        referee=_referee_name(raw),
        notes=notes,
    )

