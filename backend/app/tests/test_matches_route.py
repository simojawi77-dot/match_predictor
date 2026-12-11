"""Regression tests for explicit match status filters."""
from app.routes import matches


def test_explicit_finished_filter_is_forwarded(monkeypatch):
    calls = []
    monkeypatch.setattr(matches, "get_matches", lambda **kwargs: calls.append(kwargs) or [])
    monkeypatch.setattr(matches, "get_upcoming_matches", lambda **kwargs: (_ for _ in ()).throw(AssertionError("unexpected upcoming query")))
    result = matches.list_matches(date_from=None, date_to=None, competition=None, status="FINISHED", upcoming=True)
    assert result.count == 0
    assert calls[0]["status"] == "FINISHED"


def test_default_no_filters_uses_upcoming(monkeypatch):
    monkeypatch.setattr(matches, "get_upcoming_matches", lambda **kwargs: [])
    result = matches.list_matches(date_from=None, date_to=None, competition=None, status=None, upcoming=True)
    assert result.count == 0
