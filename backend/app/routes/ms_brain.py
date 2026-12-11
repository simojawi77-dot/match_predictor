"""Standalone opt-in MS Brain endpoint. No sports API or LLM API is called."""
from fastapi import APIRouter

from app.services.ms_brain import BrainRequest, analyze

router = APIRouter(prefix="/api/ai", tags=["MS Brain experimental"])


@router.get("/capabilities")
def capabilities():
    return {
        "name": "MS Brain",
        "version": "v0.1",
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
    return analyze(request)
