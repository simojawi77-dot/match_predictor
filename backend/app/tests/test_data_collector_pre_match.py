"""Pre-match form filtering is local, chronological and conservative."""
from datetime import datetime, timezone
from app.services.data_collector import _prematch_finished_matches, collect_match_data


def game(number, when, status="FINISHED", score=(2, 1)):
    return {
        "id": number, "utcDate": when, "status": status,
        "homeTeam": {"id": 1}, "awayTeam": {"id": 2},
        "score": {"fullTime": {"home": score[0], "away": score[1]}},
    }


def test_prematch_filter_ignores_future_target_unfinished_and_last_hour():
    cutoff = datetime(2026, 12, 11, 19, tzinfo=timezone.utc)
    games = [
        game(100, "2026-12-11T19:00:00Z"),
        game(101, "2026-12-09T19:00:00Z"),
        game(102, "2026-12-12T19:00:00Z"),
        game(103, "2026-12-11T17:00:00Z"),
        game(104, "2026-12-08T19:00:00Z", status="SCHEDULED"),
        game(105, "2026-12-01T19:00:00Z"),
    ]
    actual = _prematch_finished_matches(games, 1, 100, cutoff)
    assert [m["id"] for m in actual] == [101, 105]


def test_season_games_do_not_overwrite_form_sample(monkeypatch):
    from app.services import football_service
    target = {
        "id": 100, "utcDate": "2026-12-11T19:00:00Z",
        "competition": {"code": "PL", "name": "Premier League"},
        "homeTeam": {"id": 1, "name": "Alpha"},
        "awayTeam": {"id": 2, "name": "Beta"},
    }
    monkeypatch.setattr(football_service, "get_match", lambda _: target)
    monkeypatch.setattr(football_service, "get_team_matches",
                        lambda team_id, limit=10: [game(101, "2026-12-09T19:00:00Z")])
    monkeypatch.setattr(football_service, "get_team", lambda _: {})
    monkeypatch.setattr(football_service, "get_standings",
                        lambda _: [{"team": {"id": 1}, "position": 3, "playedGames": 26}])
    data = collect_match_data(100)
    assert data.home.played == 1
    assert data.home.season_played == 26
    assert data.home.wins == 1
    assert data.away.played == 1
    assert "verified_absences_and_returnees" in data.home.unavailable_data
