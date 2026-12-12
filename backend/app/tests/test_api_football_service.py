"""Offline tests: no live quota use and no secrets in repository."""
from datetime import date
from types import SimpleNamespace

import pytest

from app.services import api_football_service as api


class FakeResponse:
    status_code = 200
    ok = True

    def json(self):
        return {"errors": [], "response": [{
            "fixture": {"id": 42, "date": "2026-12-12T15:00:00+00:00", "status": {"short": "NS"}},
            "league": {"id": 39, "name": "Test league"},
            "teams": {"home": {"id": 1, "name": "Home"}, "away": {"id": 2, "name": "Away"}},
            "goals": {"home": None, "away": None},
        }]}


def test_requires_key(monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: SimpleNamespace(api_football_key=""))
    with pytest.raises(api.APIFootballError, match="not configured"):
        api.get_fixtures(date(2026, 12, 13))


def test_fixture_mapping_and_cached_calls(monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: SimpleNamespace(api_football_key="fake-testing-key"))
    saved = {}
    monkeypatch.setattr(api.cache, "get", lambda key: saved.get(key))
    monkeypatch.setattr(api.cache, "set", lambda key, value, ttl=None: saved.__setitem__(key, value))
    calls = []

    def fake_get(url, params, headers, timeout):
        calls.append((url, params, headers))
        assert "x-apisports-key" in headers
        return FakeResponse()

    monkeypatch.setattr(api.requests, "get", fake_get)
    day = date(2026, 12, 12)
    first = api.get_fixtures(day)
    second = api.get_fixtures(day)
    assert first == second
    assert len(calls) == 1
    assert first[0]["provider_fixture_id"] == 42
    assert first[0]["provider"] == "api_football"
