"""Offline regressions for data loading and missing provider configuration."""
from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.main import app
from app.core.http_client import ApiError
from app.services.football_service import FootballDataError


def match(number, status, *, full_time=None, missing_home=False):
    return {
        "id": number,
        "utcDate": "2026-12-11T20:00:00Z",
        "status": status,
        "competition": {"name": "Demo", "code": "PL"},
        "season": {"startDate": "2026-08-01"},
        "homeTeam": {} if missing_home else {"id": 1, "name": "Home FC"},
        "awayTeam": {"id": 2, "shortName": "Away FC"},
        "score": {"fullTime": full_time},
    }


def test_scheduled_includes_timed_with_one_request(monkeypatch):
    seen = []
    def get_matches(**kwargs):
        seen.append(kwargs)
        return [
            match(1, "SCHEDULED"),
            match(2, "TIMED"),
            match(3, "FINISHED", full_time={"home": 1, "away": 2}),
        ]
    monkeypatch.setattr("app.routes.matches.get_matches", get_matches)
    with TestClient(app) as client:
        result = client.get("/api/matches?status=SCHEDULED")
    assert result.status_code == 200
    assert [item["id"] for item in result.json()["matches"]] == [1, 2]
    assert seen[0]["status"] is None
    assert seen[0]["date_from"] == date.today()
    assert seen[0]["date_to"] == date.today() + timedelta(days=7)
    assert len(seen) == 1


def test_finished_filter_not_ignored(monkeypatch):
    seen = []
    def get_matches(**kwargs):
        seen.append(kwargs)
        return [
            match(1, "SCHEDULED"),
            match(2, "FINISHED", full_time={"home": 0, "away": 1}),
        ]
    monkeypatch.setattr("app.routes.matches.get_matches", get_matches)
    with TestClient(app) as client:
        result = client.get("/api/matches?status=FINISHED&competition=PL")
    assert result.status_code == 200
    assert [item["id"] for item in result.json()["matches"]] == [2]
    assert seen[0]["status"] == "FINISHED"
    assert seen[0]["competition"] == "PL"
    assert seen[0]["date_from"] == date.today() - timedelta(days=7)
    assert seen[0]["date_to"] == date.today()


def test_empty_status_means_all(monkeypatch):
    seen = []
    monkeypatch.setattr(
        "app.routes.matches.get_matches",
        lambda **kwargs: seen.append(kwargs) or [
            match(1, "TIMED"), match(2, "FINISHED", full_time={"home": 1, "away": 1})
        ],
    )
    with TestClient(app) as client:
        response = client.get("/api/matches?status=")
    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert seen[0]["status"] is None
    assert seen[0]["date_from"] == date.today() - timedelta(days=7)


def test_partial_date_filter_sends_both_bounds(monkeypatch):
    seen = []
    monkeypatch.setattr(
        "app.routes.matches.get_matches", lambda **kwargs: seen.append(kwargs) or []
    )
    with TestClient(app) as client:
        response = client.get("/api/matches?date_from=2026-12-01&upcoming=false")
    assert response.status_code == 200
    assert seen[0]["date_from"] == date(2026, 12, 1)
    assert seen[0]["date_to"] == date(2026, 12, 8)


def test_bad_date_range_rejected_without_network(monkeypatch):
    def fail(**kwargs):
        raise AssertionError("No provider request expected")
    monkeypatch.setattr("app.routes.matches.get_matches", fail)
    with TestClient(app) as client:
        response = client.get(
            "/api/matches?date_from=2026-12-11&date_to=2026-12-01"
        )
    assert response.status_code == 422


def test_missing_team_name_is_nullable(monkeypatch):
    monkeypatch.setattr(
        "app.routes.matches.get_matches",
        lambda **kwargs: [match(1, "TIMED", missing_home=True)],
    )
    with TestClient(app) as client:
        response = client.get("/api/matches?status=SCHEDULED")
    assert response.status_code == 200
    assert response.json()["matches"][0]["home_team"] is None
    assert response.json()["matches"][0]["away_team"]["name"] == "Away FC"


def test_missing_key_sends_no_external_request(monkeypatch):
    from app.services import football_service
    monkeypatch.setattr(football_service._settings, "football_api_key", "")
    def forbidden(*args, **kwargs):
        raise AssertionError("No outgoing requests without a key")
    monkeypatch.setattr(football_service._client, "get", forbidden)
    with TestClient(app) as client:
        result = client.get("/api/matches?status=SCHEDULED")
        diagnostic = client.get("/api/matches/data-status")
    assert result.status_code == 503
    assert "FOOTBALL_API_KEY" in result.json()["detail"]
    assert diagnostic.status_code == 200
    assert diagnostic.json()["football_data"]["key_configured"] is False
    assert "your_football_data_key" not in str(diagnostic.json())


def test_upstream_error_body_is_not_exposed(monkeypatch):
    def failing(**kwargs):
        try:
            raise ApiError(429, "SECRET_IN_UPSTREAM_BODY")
        except ApiError as exc:
            raise FootballDataError("SECRET_IN_UPSTREAM_BODY") from exc
    monkeypatch.setattr("app.routes.matches.get_matches", failing)
    with TestClient(app) as client:
        result = client.get("/api/matches?status=FINISHED")
    assert result.status_code == 429
    assert "SECRET_IN_UPSTREAM_BODY" not in str(result.json())


def test_default_upcoming_still_costs_one_call(monkeypatch):
    seen = []
    def fake(**kwargs):
        seen.append(kwargs)
        return [match(1, "SCHEDULED"), match(2, "TIMED")]
    monkeypatch.setattr("app.routes.matches.get_matches", fake)
    with TestClient(app) as client:
        result = client.get("/api/matches")
    assert result.status_code == 200
    assert result.json()["count"] == 2
    assert len(seen) == 1


def test_existing_cached_results_load_even_when_api_key_missing(monkeypatch):
    from app.services import football_service
    from app.core.cache import cache

    monkeypatch.setattr(football_service._settings, "football_api_key", "")
    monkeypatch.setattr(
        cache, "get",
        lambda key: {
            "matches": [match(1, "TIMED")]
        } if key.startswith("matches:") else None,
    )
    def forbidden(*args, **kwargs):
        raise AssertionError("Cache-only mode must not contact the upstream API")
    monkeypatch.setattr(football_service._client, "get", forbidden)

    with TestClient(app) as client:
        response = client.get("/api/matches?status=SCHEDULED")
    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_diagnostic_does_not_claim_redis_guard_when_not_deployed():
    with TestClient(app) as client:
        response = client.get("/api/matches/data-status")
    assert response.status_code == 200
    assert response.json()["redis"]["provider_requests_need_redis"] is False


def test_missing_key_is_handled_by_analysis_team_and_standings_routes(monkeypatch):
    from app.services import football_service
    monkeypatch.setattr(football_service._settings, "football_api_key", "")
    def forbidden(*args, **kwargs):
        raise AssertionError("No external API call when a key is missing")
    monkeypatch.setattr(football_service._client, "get", forbidden)
    with TestClient(app) as client:
        for path in (
            "/api/matches/competitions",
            "/api/teams/1",
            "/api/teams/1/matches",
            "/api/standings/PL",
            "/api/analysis/999?force=true",
        ):
            res = client.get(path)
            assert res.status_code == 503, (path, res.text)
            assert "FOOTBALL_API_KEY" in res.json()["detail"]
