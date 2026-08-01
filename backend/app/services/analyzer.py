"""Main orchestrator — runs all ten analysis stages for a match."""
from __future__ import annotations

from typing import Any

from app.core.cache import cache
from app.models.schemas import MatchAnalysisResult
from app.services.data_collector import MatchRawData, collect_match_data
from app.services.news_service import get_team_news
from app.services.predictor import predict
from app.services.report import build_report
from app.services.scoring import score_match


def analyze_match(match_id: int, force: bool = False) -> MatchAnalysisResult:
    """Analyse a match end-to-end.

    :param match_id: Football-Data match id.
    :param force: skip the cache when True.
    """
    cache_key = f"analysis:{match_id}"
    if not force:
        cached = cache.get(cache_key)
        if cached is not None:
            return MatchAnalysisResult(**cached)

    # Stage 1: collect raw data.
    raw: MatchRawData = collect_match_data(match_id)

    # Stage 2: news (raw articles gathered for the two teams).
    news_articles = get_team_news(raw.home.name, raw.away.name)

    # Stage 8: scoring (internally uses stages 3,4,5,6,7 features).
    score_result = score_match(raw)

    # Stage 9: prediction.
    prediction = predict(raw, score_result)

    # Stage 10: report.
    result = build_report(raw, score_result, prediction, news_articles)

    cache.set(cache_key, result.model_dump(mode="json"))
    return result


def get_prediction_history(match_id: int) -> list[dict[str, Any]]:
    """Return cached analysis snapshots for a match (currently just the latest)."""
    cache_key = f"analysis:{match_id}"
    cached = cache.get(cache_key)
    if cached is None:
        return []
    return [cached]

