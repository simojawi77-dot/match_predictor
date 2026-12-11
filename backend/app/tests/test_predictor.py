"""Tests for the prediction logic (Stage 9)."""
from app.services.data_collector import MatchRawData, TeamRawData
from app.services.predictor import predict
from app.services.scoring import ScoreResult


def _raw() -> MatchRawData:
    return MatchRawData(
        competition="Premier League",
        home=TeamRawData(name="Home FC", played=10, wins=6, draws=2, losses=2),
        away=TeamRawData(name="Away FC", played=10, wins=3, draws=2, losses=5),
    )


def test_probabilities_sum_to_100():
    raw = _raw()
    result = ScoreResult(home_score=15.0, away_score=-2.0)
    pred = predict(raw, result)
    total = pred.home_win_probability + pred.draw_probability + pred.away_win_probability
    assert abs(total - 100.0) < 1.0


def test_stronger_home_has_higher_win_probability():
    raw = _raw()
    result = ScoreResult(home_score=20.0, away_score=0.0)
    pred = predict(raw, result)
    assert pred.home_win_probability > pred.away_win_probability
    assert pred.predicted_home_goals >= pred.predicted_away_goals


def test_draw_probability_is_nonzero():
    raw = _raw()
    for home, away in ((0.0, 0.0), (15.0, -2.0), (30.0, -30.0)):
        pred = predict(raw, ScoreResult(home_score=home, away_score=away))
        assert pred.draw_probability > 0
        assert abs(
            pred.home_win_probability + pred.draw_probability
            + pred.away_win_probability - 100.0
        ) < 0.1


def test_equal_scores_produce_balanced_probabilities():
    raw = _raw()
    result = ScoreResult(home_score=5.0, away_score=5.0)
    pred = predict(raw, result)
    assert abs(pred.home_win_probability - pred.away_win_probability) < 10.0


def test_confidence_bounds():
    raw = _raw()
    result = ScoreResult(home_score=30.0, away_score=-30.0)
    pred = predict(raw, result)
    assert 0.05 <= pred.confidence <= 0.95

