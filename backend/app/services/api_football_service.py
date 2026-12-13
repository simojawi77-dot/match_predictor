"""API-Football (API-Sports v3) read-only provider.

This adapter never exports secrets. It deliberately keeps provider fixture IDs
separate from Football-Data.org match IDs used by the existing analysis engine.
"""
from __future__ import annotations

from datetime import date
from typing import Any

import requests

from app.config import get_settings
from app.core.cache import cache


class APIFootballError(Exception):
    """Provider configuration, quota, transport, or API failure."""


def get_fixtures(day: date) -> list[dict[str, Any]]:
    """Retrieve a single day with one request (unless cached)."""
    return _fetch_fixtures({"date": day.isoformat()}, f"date:{day.isoformat()}")


def get_fixtures_between(start: date, end: date) -> list[dict[str, Any]]:
    """Retrieve a date window with ONE API request to preserve the free quota."""
    if end < start:
        raise APIFootballError("Invalid date range: end precedes start")
    if (end - start).days > 13:
        raise APIFootballError("Date range must not exceed 14 days")
    return _fetch_fixtures(
        {"from": start.isoformat(), "to": end.isoformat()},
        f"range:{start.isoformat()}:{end.isoformat()}",
    )


def _fetch_fixtures(params: dict[str, str], suffix: str) -> list[dict[str, Any]]:
    settings = get_settings()
    if not settings.api_football_key:
        raise APIFootballError("API_FOOTBALL_KEY is not configured")

    cache_key = f"api_football:v3:fixtures:{suffix}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    # A generous TTL avoids spending the 100/day free allowance on page refreshes.
    try:
        response = requests.get(
            "https://v3.football.api-sports.io/fixtures",
            params=params,
            headers={"x-apisports-key": settings.api_football_key},
            timeout=12,
        )
    except requests.RequestException as exc:
        raise APIFootballError(f"Network error: {type(exc).__name__}") from exc

    if response.status_code == 429:
        raise APIFootballError("API-Football rate limit reached")
    if response.status_code in (401, 403):
        raise APIFootballError("API-Football authentication or subscription rejected")
    if not response.ok:
        raise APIFootballError(f"API-Football HTTP {response.status_code}")

    try:
        payload: dict[str, Any] = response.json()
    except ValueError as exc:
        raise APIFootballError("API-Football returned invalid JSON") from exc
    if payload.get("errors"):
        # Avoid returning external error text: it may contain sensitive request metadata.
        raise APIFootballError("API-Football reported a provider error; inspect the API dashboard")
    fixtures = payload.get("response")
    if not isinstance(fixtures, list):
        raise APIFootballError("API-Football response has no fixtures list")

    result = []
    for item in fixtures:
        fixture = item.get("fixture") or {}
        teams = item.get("teams") or {}
        league = item.get("league") or {}
        score = item.get("score") or {}
        result.append({
            "provider": "api_football",
            "provider_fixture_id": fixture.get("id"),
            "date": fixture.get("date"),
            "status": (fixture.get("status") or {}).get("short"),
            "league": {"id": league.get("id"), "name": league.get("name")},
            "home": {"id": (teams.get("home") or {}).get("id"), "name": (teams.get("home") or {}).get("name")},
            "away": {"id": (teams.get("away") or {}).get("id"), "name": (teams.get("away") or {}).get("name")},
            "goals": item.get("goals"),
            "half_time": score.get("halftime"),
        })
    cache.set(cache_key, result, ttl=1800)
    return result
