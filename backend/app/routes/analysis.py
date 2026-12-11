"""Match analysis endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import MatchAnalysisResult
from app.core.provider_errors import football_provider_http_error
from app.services.football_service import FootballDataError
from app.services.analyzer import analyze_match, get_prediction_history

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/{match_id}", response_model=MatchAnalysisResult)
def get_analysis(
    match_id: int,
    force: bool = Query(False, description="تجاهل الكاش وإعادة التحليل"),
) -> MatchAnalysisResult:
    """Run the full ten-stage analysis for a match."""
    try:
        return analyze_match(match_id, force=force)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FootballDataError as exc:
        raise football_provider_http_error(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"تحليل المباراة فشل: {exc}") from exc


@router.get("/{match_id}/history")
def analysis_history(match_id: int):
    """Return cached analysis snapshots for a match."""
    return get_prediction_history(match_id)

