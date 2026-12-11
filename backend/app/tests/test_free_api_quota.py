"""Offline checks for external free-provider request budgets."""
import pytest

from app.core.cache import cache
from app.core.http_client import HttpClient, ApiError


class FakeRedis:
    def __init__(self):
        self.calls = 0

    def eval(self, script, key_count, key, limit, period_ms, identifier):
        assert "ZREMRANGEBYSCORE" in script
        self.calls += 1
        return int(self.calls <= limit)


def test_fails_closed_without_redis(monkeypatch):
    monkeypatch.setattr(cache, "_redis", None)
    assert not cache.reserve_external_request("football-data", 8, 60000)


def test_respects_local_budget(monkeypatch):
    monkeypatch.setattr(cache, "_redis", FakeRedis())
    assert [cache.reserve_external_request("football-data", 2, 60000) for _ in range(3)] == [True, True, False]


def test_no_network_without_quota(monkeypatch):
    monkeypatch.setattr(cache, "_redis", None)
    client = HttpClient("https://api.football-data.org/v4")
    with pytest.raises(ApiError) as exc:
        client.get("matches", use_cache=False)
    assert exc.value.status_code == 429
