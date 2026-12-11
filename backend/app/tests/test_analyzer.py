"""Integration tests for the full analysis pipeline."""
import pytest

from app.services.analyzer import analyze_match
from app.services.data_collector import (
    MatchRawData,
    TeamRawData,
    collect_match_data,
)


def test_analyze_match_returns_result_when_api_works(monkeypatch):
    """Run the pipeline with a mocked data collector."""

    def fake_collect(match_id):
        return MatchRawData(
            match={"id": match_id, "stage": "REGULAR_SEASON"},
            competition="Premier League",
            home=TeamRawData(
                name="Home FC",
                played=10,
                wins=7,
                draws=2,
                losses=1,
                goals_for=22,
                goals_against=8,
                position=1,
            ),
            away=TeamRawData(
                name="Away FC",
                played=10,
                wins=2,
                draws=3,
                losses=5,
                goals_for=10,
                goals_against=18,
                position=17,
            ),
        )

    monkeypatch.setattr("app.services.analyzer.collect_match_data", fake_collect)
    monkeypatch.setattr(
        "app.services.analyzer.get_team_news",
        lambda h, a: [],
    )

    result = analyze_match(999, force=True)
    assert result.home_team == "Home FC"
    assert result.away_team == "Away FC"
    assert result.home_win_probability > result.away_win_probability
    assert result.reason
    assert result.confidence >= 0.05


def test_collect_match_data_raises_for_missing_match(monkeypatch):
    def fake_get_match(match_id):
        return {}

    monkeypatch.setattr(
        "app.services.football_service.get_match", fake_get_match
    )
    with pytest.raises(ValueError):
        collect_match_data(12345)



def test_missing_team_history_is_reported(monkeypatch):
    from app.services import football_service
    from app.services import thesportsdb_service

    monkeypatch.setattr(football_service, "get_match", lambda match_id: {
        "id": match_id, "homeTeam": {"id": 1, "name": "Home"},
        "awayTeam": {"id": 2, "name": "Away"}, "competition": {"code": "PL"},
    })
    monkeypatch.setattr(football_service, "get_team_matches", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("rate limit")))
    monkeypatch.setattr(football_service, "get_standings", lambda *args: [])
    monkeypatch.setattr(thesportsdb_service, "get_team_players", lambda *args: [])
    monkeypatch.setattr(thesportsdb_service, "get_player_injuries", lambda *args: [])
    monkeypatch.setattr(thesportsdb_service, "get_next_events", lambda *args: [])
    result = collect_match_data(123)
    assert result.home.played is None
    assert result.away.played is None
    assert any("rate limit" in err for err in result.data_errors)
