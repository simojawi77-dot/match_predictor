"""Stage 10 — Final report builder.

Assembles the human-readable explanation: stats, impactful news, missing
players, positive/negative factors and the reasoning behind the forecast.
"""
from __future__ import annotations

from app.models.schemas import Factor, MatchAnalysisResult
from app.services.coach_analyzer import analyze_coach
from app.services.conditions_analyzer import analyze_conditions
from app.services.data_collector import MatchRawData
from app.services.importance_analyzer import analyze_importance
from app.services.injury_analyzer import analyze_injuries
from app.services.news_analyzer import analyze_news
from app.services.player_analyzer import analyze_players
from app.services.predictor import Prediction
from app.services.scoring import ScoreResult


def _positive_negative(factors: list[Factor]) -> tuple[list[str], list[str]]:
    positive = [f.description for f in factors if f.impact == "positive"]
    negative = [f.description for f in factors if f.impact == "negative"]
    return positive, negative


def _reason_text(
    raw: MatchRawData,
    prediction: Prediction,
    score_result: ScoreResult,
) -> str:
    """Generate an Arabic explanation of the final forecast."""
    delta = score_result.home_score - score_result.away_score
    favourite = raw.home.name if delta >= 0 else raw.away.name
    if abs(delta) < 3:
        verdict = "مباراة متكافئة للغاية"
    elif abs(delta) < 12:
        verdict = f"أفضلية نسبية لـ {favourite}"
    else:
        verdict = f"تفوق واضح متوقع لـ {favourite}"

    parts = [
        verdict,
        f"نقاط التقييم: {raw.home.name} {score_result.home_score:.1f} — "
        f"{raw.away.name} {score_result.away_score:.1f}",
    ]
    if prediction.level == "high":
        parts.append("مستوى الثقة في التوقع مرتفع")
    elif prediction.level == "low":
        parts.append("مستوى الثقة منخفض بسبب نقص البيانات")

    injuries_home = analyze_injuries(raw.home)
    injuries_away = analyze_injuries(raw.away)
    if injuries_home or injuries_away:
        parts.append(
            f"الغيابات: {raw.home.name} ({len(injuries_home)}) — "
            f"{raw.away.name} ({len(injuries_away)})"
        )
    return "، ".join(parts)


def build_report(
    raw: MatchRawData,
    score_result: ScoreResult,
    prediction: Prediction,
    news_articles: list,
) -> MatchAnalysisResult:
    """Assemble every analysis stage into a single result DTO."""
    positive, negative = _positive_negative(score_result.factors)

    # Compose the predicted score string.
    predicted_score = (
        f"{int(round(prediction.predicted_home_goals))}-"
        f"{int(round(prediction.predicted_away_goals))}"
    )

    return MatchAnalysisResult(
        match_id=raw.match.get("id") or 0,
        home_team=raw.home.name,
        away_team=raw.away.name,
        competition=raw.competition,
        summary=predicted_score,
        home_win_probability=prediction.home_win_probability,
        draw_probability=prediction.draw_probability,
        away_win_probability=prediction.away_win_probability,
        predicted_score=predicted_score,
        confidence=prediction.confidence,
        level=prediction.level,  # type: ignore[arg-type]
        factors=score_result.factors,
        news=analyze_news(news_articles),
        injuries=[*analyze_injuries(raw.home), *analyze_injuries(raw.away)],
        importance=analyze_importance(raw),
        strengths=[],
        coaches=[analyze_coach(raw.home), analyze_coach(raw.away)],
        conditions=analyze_conditions(raw),
        positive_factors=positive,
        negative_factors=negative,
        reason=_reason_text(raw, prediction, score_result),
        meta={
            "players_home": analyze_players(raw.home),
            "players_away": analyze_players(raw.away),
            "ms_analyse": {
                "model_status": "uncalibrated_baseline",
                "comparable_opponents": "unavailable_without_verified_opponent_strength_and_style",
                "open_scenario": "unavailable_without_calibrated_parameters",
                "closed_scenario": "unavailable_without_calibrated_parameters",
                "six_goal_time_windows": "unavailable_without_goal_event_data",
                "shots_on_target": "descriptive_only",
                "missing_data": {
                    "home": raw.home.unavailable_data,
                    "away": raw.away.unavailable_data,
                },
                "recent_form_games": {
                    "home": raw.home.played,
                    "away": raw.away.played,
                },
                "season_played": {
                    "home": raw.home.season_played,
                    "away": raw.away.season_played,
                },
            },
        },
    )

