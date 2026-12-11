"""Offline tests for the first trainable, abstaining MS Brain prototype."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.services.ms_brain import (
    BrainRequest, GoalEvent, HistoricalGame, analyze, _market_probabilities,
)

UTC = timezone.utc
BASE = datetime(2026, 9, 1, tzinfo=UTC)
TARGET = BASE + timedelta(days=120)


def game(i, *, regime=None, goal_events=None, strength=False):
    kickoff = BASE + timedelta(days=i)
    if regime == "open":
        home_goals, away_goals = (4, 2)
    elif regime == "closed":
        home_goals, away_goals = (1, 0)
    else:
        home_goals, away_goals = (2 + (i % 3 == 0), 1)
    return HistoricalGame(
        match_id=i + 10,
        source="offline-test-fixture",
        kickoff_at=kickoff,
        available_at=kickoff + timedelta(hours=4),
        home_id=1 + (i % 6),
        away_id=1 + ((i + 1) % 6),
        home_goals=home_goals,
        away_goals=away_goals,
        observed_regime=regime,
        goal_events=goal_events,
        home_strength_pre=0.6 if strength else None,
        away_strength_pre=0.5 if strength else None,
        rating_source="test-offline-ratings" if strength else None,
        home_style="possession" if strength else None,
        away_style="counter" if strength else None,
        style_source="test-offline-styles" if strength else None,
    )


def request(history, **values):
    params = dict(
        match_id=9999,
        home_id=1,
        away_id=2,
        kickoff_at=TARGET,
        cutoff_at=TARGET - timedelta(hours=2),
        history=history,
    )
    params.update(values)
    return BrainRequest(**params)


def test_absent_training_data_returns_no_numeric_markets():
    result = analyze(request([]))
    assert result["status"] == "insufficient_training_history"
    assert result["baseline"] is None
    assert result["conditional_scenarios"]["open"] is None
    assert result["reliability"]["r_upper_bound"] <= 0.44


def test_scoreline_market_math_is_coherent():
    p = _market_probabilities(1.65, 1.2)
    assert abs(p["home_win"] + p["away_win"] + p["draw"] - 1) < 0.0002
    assert abs(p["btts_yes"] + p["btts_no"] - 1) < 0.0002
    assert abs(p["over_2_5"] + p["under_2_5"] - 1) < 0.0002
    assert abs(p["over_3_5"] + p["under_3_5"] - 1) < 0.0002
    assert p["over_3_5"] < p["over_2_5"]
    assert "over_1_5" not in p
    assert "over_0_5" not in p
    assert "shots_on_target" not in p


def test_learned_baseline_uses_real_historical_outcomes():
    result = analyze(request([game(i) for i in range(80)]))
    assert result["status"] == "exploratory_unvalidated"
    assert result["baseline"] is not None
    p = result["baseline"]["markets"]
    assert p["draw"] > 0
    assert result["conditional_scenarios"]["open"] is None
    assert result["conditional_scenarios"]["closed"] is None
    assert result["reliability"]["calibrated"] is False


def test_open_and_closed_only_if_independently_labeled_samples_qualify():
    data = [game(i, regime="open" if i % 2 else "closed") for i in range(96)]
    result = analyze(request(data))
    open_s = result["conditional_scenarios"]["open"]
    closed_s = result["conditional_scenarios"]["closed"]
    assert open_s is not None
    assert closed_s is not None
    assert open_s["markets"]["over_2_5"] > closed_s["markets"]["over_2_5"]
    assert "regime_likelihood" not in result


def test_future_and_late_published_results_are_excluded():
    history = [game(i) for i in range(40)]
    late = game(41).model_copy(
        update={"available_at": TARGET + timedelta(days=1)}
    )
    future = game(42).model_copy(
        update={"kickoff_at": TARGET + timedelta(days=2),
                "available_at": TARGET + timedelta(days=3)}
    )
    result = analyze(request(history + [late, future]))
    assert result["data"]["eligible_matches"] == 40
    assert result["status"] == "exploratory_unvalidated"


def test_same_opponent_strength_and_style_as_evidence_only():
    history = [game(i, strength=True) for i in range(60)]
    result = analyze(
        request(
            history,
            home_strength_pre=0.6,
            away_strength_pre=0.5,
            rating_source="test-offline-ratings",
            home_style="possession",
            away_style="counter",
            style_source="test-offline-styles",
        )
    )
    assert result["comparable_opponents"]["home"]["count"] > 0
    assert result["comparable_opponents"]["home"]["style_matched"] is True
    assert result["comparable_opponents"]["home"]["influences_probability"] is False


def test_full_goal_events_required_to_analyze_six_windows():
    with pytest.raises(ValidationError):
        game(1, goal_events=[GoalEvent(minute=12, side="home")])
    assert analyze(request([game(i) for i in range(50)]))["goal_periods"]["status"] == "unavailable"


def test_rejects_odds_and_duplicate_history():
    with pytest.raises(ValidationError):
        BrainRequest(**{**request([]).model_dump(), "odds": 1.5})
    with pytest.raises(ValidationError):
        request([game(1), game(1)])


def test_api_is_offline_and_does_not_consume_sports_provider_quota(monkeypatch):
    import requests
    def forbidden(*args, **kwargs):
        raise AssertionError("No network calls allowed in the MS Brain endpoint")
    monkeypatch.setattr(requests, "request", forbidden)
    client = TestClient(app)
    capabilities = client.get("/api/ai/capabilities")
    assert capabilities.status_code == 200
    assert capabilities.json()["requires_existing_historical_snapshots"] is True
    monkeypatch.setattr(
        "app.routes.ms_brain.get_settings",
        lambda: type("Config", (), {"ms_brain_enabled": True})(),
    )
    monkeypatch.setattr(
        "app.routes.ms_brain.cache.reserve_external_request",
        lambda name, limit, period: True,
    )
    response = client.post(
        "/api/ai/predict", json=request([]).model_dump(mode="json")
    )
    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_training_history"


def test_public_compute_is_disabled_by_default(monkeypatch):
    monkeypatch.setattr(
        "app.routes.ms_brain.get_settings",
        lambda: type("Config", (), {"ms_brain_enabled": False})(),
    )
    client = TestClient(app)
    response = client.post(
        "/api/ai/predict", json=request([]).model_dump(mode="json")
    )
    assert response.status_code == 503


def test_redis_budget_blocks_expensive_work(monkeypatch):
    monkeypatch.setattr(
        "app.routes.ms_brain.get_settings",
        lambda: type("Config", (), {"ms_brain_enabled": True})(),
    )
    monkeypatch.setattr(
        "app.routes.ms_brain.cache.reserve_external_request",
        lambda name, limit, period: False,
    )
    client = TestClient(app)
    response = client.post(
        "/api/ai/predict", json=request([]).model_dump(mode="json")
    )
    assert response.status_code == 429
