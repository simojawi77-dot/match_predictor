"""NewsAPI.org client for fetching football news."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from app.config import get_settings
from app.core.http_client import ApiError, HttpClient

_settings = get_settings()

_client = HttpClient(base_url=_settings.news_api_base_url, timeout=10)


class NewsAPIError(Exception):
    """Raised when NewsAPI cannot be reached."""


def get_news(
    team: str,
    query: str | None = None,
    days_back: int = 7,
    page_size: int = 30,
) -> list[dict[str, Any]]:
    """Fetch football news for a team from NewsAPI.

    If no API key is configured it returns an empty list so the rest of
    the pipeline can degrade gracefully.
    """
    if not _settings.news_api_enabled or not _settings.news_api_key:
        return []

    search = query or f"{team} football"
    since = (date.today() - timedelta(days=days_back)).isoformat()

    params = {
        "q": search,
        "from": since,
        "sortBy": "publishedAt",
        "language": "en",
        "pageSize": page_size,
    }

    try:
        data = _client.get(
            "everything",
            params=params,
            headers={"X-Api-Key": _settings.news_api_key},
            cache_key=f"news:{team}:{days_back}",
        )
    except ApiError as exc:
        raise NewsAPIError(str(exc)) from exc

    return data.get("articles", [])


def get_team_news(home_team: str, away_team: str) -> list[dict[str, Any]]:
    """Fetch news for both teams combined."""
    articles = []
    try:
        articles.extend(get_news(home_team))
        articles.extend(get_news(away_team))
    except NewsAPIError:
        return []
    return articles

