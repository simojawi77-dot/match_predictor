"""Standalone opt-in MS Brain endpoint. No sports API or LLM API is called."""
from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.core.cache import cache

from app.services.ms_brain import BrainRequest, analyze

router = APIRouter(prefix="/api/ai", tags=["MS Brain experimental"])


@router.get("/capabilities")
def capabilities():
    return {
        "name": "MS Brain",
        "version": "v0.1",
        "enabled": get_settings().ms_brain_enabled,
        "compute_limit": "4 predictions per rolling minute, shared Redis",
        "cost": "offline_only",
        "requires_existing_historical_snapshots": True,
        "minimum_global_matches": 40,
        "minimum_per_team": 6,
        "available_experimental_markets": [
            "1x2", "btts", "over_under_2_5", "over_under_3_5"
        ],
        "scenario_probabilities": "only if independently labeled history qualifies",
        "unavailable_without_specific_data": [
            "first_team_to_score", "first_half_result", "more_goals_half",
            "player_markets", "shots_on_target_prediction"
        ],
        "reliability": "low_until_chronological_backtesting_and_calibration",
        "notes": "No live API calls, no paid model, no odds used in probabilities",
    }


@router.post("/predict")
def offline_predict(request: BrainRequest):
    """Fit a bounded experimental model from provided pre-kickoff snapshots.

    Does not mutate the production predictor or fetch any network data.
    """
    if not get_settings().ms_brain_enabled:
        raise HTTPException(
            status_code=503,
            detail="MS Brain is disabled by default; enable only on a controlled deployment",
        )
    # Same atomic Redis sliding-window as free-provider quota safety.
    # It is deliberately fail-closed if shared Redis is unavailable.
    if not cache.reserve_external_request("ms-brain-compute", 4, 60_000):
        raise HTTPException(
            status_code=429,
            detail="MS Brain computation budget exhausted or Redis unavailable",
        )
    return analyze(request)
