"""Reusable HTTP client with retries, timeouts and caching."""
from __future__ import annotations

from typing import Any, Optional

import requests
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.core.cache import cache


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
        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            raise ApiError(
                status_code=response.status_code,
                detail=response.text[:500],
            ) from exc

        data = response.json()
        if use_cache:
            cache.set(key, data)
        return data


class ApiError(Exception):
    """Raised when an external API call fails."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"API error {status_code}: {detail}")

