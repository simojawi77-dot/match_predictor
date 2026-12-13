from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.routes import matches


def test_api_football_fallback_rejects_football_data_competition_codes(monkeypatch):
    settings = SimpleNamespace(football_api_key="", api_football_key="configured")
    monkeypatch.setattr(matches, "get_settings", lambda: settings)
    fixture_requests = []
    monkeypatch.setattr(
        matches,
        "get_fixtures_between",
        lambda *args: fixture_requests.append(args) or [],
    )

    with pytest.raises(HTTPException) as error:
        matches.list_matches(
            date_from=None,
            date_to=None,
            competition="PL",
            status=None,
            upcoming=True,
        )

    assert error.value.status_code == 422
    assert "Competition-code filtering" in error.value.detail
    assert fixture_requests == []
