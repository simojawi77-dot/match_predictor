"""Stage 9 — Final prediction.

Converts the scoring engine output into probabilities using a logistic
transformation, estimates the expected score and a confidence level.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.services.data_collector import MatchRawData
from app.services.scoring import ScoreResult


@dataclass
class Prediction:
    """The final prediction output."""

    home_win_probability: float
    draw_probability: float
    away_win_probability: float
    predicted_home_goals: float
    predicted_away_goals: float
    confidence: float
    level: str


def _sigmoid(value: float) -> float:
    """Sigmoid function mapping any real number into (0, 1)."""
    try:
        return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, value))))
    except OverflowError:
        return 1.0 if value > 0 else 0.0


def _expected_goals(score: float, base: float = 1.2) -> float:
    """Map a team score into expected goals around a baseline."""
    raw = base + score / 18.0
    return round(max(0.0, min(5.0, raw)), 2)


def _confidence_level(confidence: float) -> str:
    if confidence >= 0.7:
        return "high"
    if confidence >= 0.45:
        return "medium"
    return "low"


def _outcome_probabilities(home_goals: float, away_goals: float) -> tuple[float, float, float]:
    """Provisional independent-Poisson 1X2 model; needs backtesting/calibration."""
    def pmf(lam: float, goals: int) -> float:
        return math.exp(-lam) * lam ** goals / math.factorial(goals)

    home_p = [pmf(home_goals, k) for k in range(21)]
    away_p = [pmf(away_goals, k) for k in range(21)]
    home = sum(h * a for i, h in enumerate(home_p) for j, a in enumerate(away_p) if i > j)
    draw = sum(home_p[i] * away_p[i] for i in range(21))
    away = sum(h * a for i, h in enumerate(home_p) for j, a in enumerate(away_p) if i < j)
    total = home + draw + away
    return home / total, draw / total, away / total


def predict(raw: MatchRawData, score_result: ScoreResult) -> Prediction:
    """Produce a full prediction from raw data and scoring output."""
    delta = score_result.home_score - score_result.away_score

    # Preserve all three outcomes. Previously draw was identically zero.
    home_goals = _expected_goals(score_result.home_score)
    away_goals = _expected_goals(score_result.away_score)
    home_p, draw_p, away_p = _outcome_probabilities(home_goals, away_goals)
    home_pct = home_p * 100.0
    draw_pct = draw_p * 100.0
    away_pct = away_p * 100.0

    # Confidence: how decisive and how much data we had.
    decisiveness = abs(delta) / max(1.0, abs(delta) + 20.0)
    data_quality = min(1.0, ((raw.home.played or 0) + (raw.away.played or 0)) / 20.0)
    confidence = round(0.5 * decisiveness + 0.5 * data_quality, 3)
    confidence = max(0.05, min(0.95, confidence))

    return Prediction(
        home_win_probability=round(home_pct, 2),
        draw_probability=round(draw_pct, 2),
        away_win_probability=round(away_pct, 2),
        predicted_home_goals=home_goals,
        predicted_away_goals=away_goals,
        confidence=confidence,
        level=_confidence_level(confidence),
    )

