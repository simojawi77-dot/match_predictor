"""Redis cache client with graceful in-memory fallback.

The app must keep working even if Redis is unavailable, so every operation
is wrapped in try/except and falls back to a simple TTL dict.
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any, Optional

import redis

from app.config import get_settings


_QUOTA_LUA = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local period = tonumber(ARGV[2])
local identifier = ARGV[3]
local t = redis.call('TIME')
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
redis.call('ZREMRANGEBYSCORE', key, '-inf', now - period)
if redis.call('ZCARD', key) >= limit then return 0 end
redis.call('ZADD', key, now, identifier)
redis.call('PEXPIRE', key, period)
return 1
"""


class CacheClient:
    """Thin wrapper around Redis with an in-memory fallback."""

    def __init__(self, url: str | None = None) -> None:
        settings = get_settings()
        self._url = url or settings.redis_url
        self._ttl = settings.cache_ttl
        self._redis: Optional[redis.Redis] = None
        self._memory: dict[str, tuple[float, str]] = {}
        self._connect()

    def _connect(self) -> None:
        try:
            self._redis = redis.Redis.from_url(
                self._url, decode_responses=True, socket_connect_timeout=1
            )
            self._redis.ping()
        except Exception:
            self._redis = None

    @property
    def available(self) -> bool:
        return self._redis is not None

    def get(self, key: str) -> Any:
        """Return cached JSON-decoded value or None."""
        try:
            if self._redis is not None:
                raw = self._redis.get(key)
                if raw is None:
                    return None
                return json.loads(raw)
        except Exception:
            pass
        # in-memory fallback
        item = self._memory.get(key)
        if item is None:
            return None
        expires_at, raw = item
        if time.time() > expires_at:
            self._memory.pop(key, None)
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Store a JSON-serialisable value."""
        ttl = ttl or self._ttl
        try:
            raw = json.dumps(value, default=str)
        except Exception:
            raw = json.dumps(str(value))
        try:
            if self._redis is not None:
                self._redis.setex(key, ttl, raw)
                return
        except Exception:
            pass
        self._memory[key] = (time.time() + ttl, raw)

    def reserve_external_request(self, provider: str, limit: int, period_ms: int) -> bool:
        """Atomic rolling quota across all workers; fail closed without Redis."""
        if self._redis is None:
            return False
        try:
            return bool(
                self._redis.eval(
                    _QUOTA_LUA, 1, f"external-quota:{provider}",
                    limit, period_ms, uuid.uuid4().hex,
                )
            )
        except Exception:
            return False

    def delete(self, key: str) -> None:
        try:
            if self._redis is not None:
                self._redis.delete(key)
        except Exception:
            pass
        self._memory.pop(key, None)


cache: CacheClient = CacheClient()

