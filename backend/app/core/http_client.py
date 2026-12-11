"""Reusable HTTP client with retries, timeouts and caching."""
from __future__ import annotations

from typing import Any, Optional
from urllib.parse import urlsplit

import requests
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.core.cache import cache

# Safe margins under official free tiers (Football-Data 10/min,
# TheSportsDB 30/min, NewsAPI Developer 100/day).
_PROVIDER_LIMITS = {
    "api.football-data.org": ("football-data", 8, 60_000),
    "www.thesportsdb.com": ("thesportsdb", 24, 60_000),
    "api.thesportsdb.com": ("thesportsdb", 24, 60_000),
    "newsapi.org": ("newsapi", 80, 86_400_000),
}


class HttpClient:
    """Simple wrapper around requests with retry + optional cache."""

    def __init__(
        self,
        base_url: str,
        default_headers: Optional[dict[str, str]] = None,
        timeout: int = 10,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.default_headers = default_headers or {}
        self.timeout = timeout
        self._provider_budget = _PROVIDER_LIMITS.get(
            (urlsplit(self.base_url).hostname or "").lower()
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=5),
        retry=retry_if_exception_type((requests.ConnectionError, requests.Timeout)),
        reraise=True,
    )
    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        merged = {**self.default_headers, **(headers or {})}
        if self._provider_budget is not None:
            provider, max_calls, period_ms = self._provider_budget
            if cache.get(f"external-cooldown:{provider}") is not None:
                raise ApiError(429, "Provider is in cooldown")
            if not cache.reserve_external_request(provider, max_calls, period_ms):
                raise ApiError(429, "Free-tier budget exhausted or Redis unavailable")
        return requests.request(
            method, url, params=params, headers=merged, timeout=self.timeout
        )

    def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        use_cache: bool = True,
        cache_key: str | None = None,
        cache_ttl: int | None = None,
    ) -> Any:
        """Perform a GET and return decoded JSON.

        When ``use_cache`` is True the result is cached (default TTL).
        """
        key = cache_key or f"http:{self.base_url}:{path}:{sorted((params or {}).items())}"
        if use_cache:
            cached = cache.get(key)
            if cached is not None:
                return cached

        response = self._request("GET", path, params=params, headers=headers)
        if response.status_code == 429 and self._provider_budget is not None:
            provider = self._provider_budget[0]
            try:
                retry_seconds = int(response.headers.get("Retry-After", "60"))
            except (TypeError, ValueError):
                retry_seconds = 60
            cache.set(
                f"external-cooldown:{provider}", True,
                ttl=max(60, min(3600, retry_seconds)),
            )
        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            raise ApiError(
                status_code=response.status_code,
                detail=response.text[:500],
            ) from exc

        data = response.json()
        if use_cache:
            cache.set(key, data, ttl=cache_ttl)
        return data


class ApiError(Exception):
    """Raised when an external API call fails."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API error {status_code}: {detail}")

