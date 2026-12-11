"""MS Brain v0.1: small, offline-trained football goals model.

No third-party AI, sports API, paid provider or live request is used here.
This is an experimental statistical model, not an externally calibrated
probability system. Tactical scenarios and time markets are abstained from
unless independently supported by input data.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from math import exp, log
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

MIN_GLOBAL_GAMES = 40
MIN_TEAM_GAMES = 6
MAX_HISTORY_GAMES = 800
STRENGTH_DISTANCE_FOR_DISPLAY = 0.15  # descriptive retrieval only; NOT a model weight

TacticalStyle = Literal["high_press", "possession", "counter", "low_block", "mixed"]
Regime = Literal["open", "closed"]
GoalSide = Literal["home", "away"]


class GoalEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minute: int = Field(ge=1, le=90)
    stoppage: int = Field(default=0, ge=0, le=30)
    side: GoalSide


class HistoricalGame(BaseModel):
    """One observed result with provenance and its availability timestamp."""

    model_config = ConfigDict(extra="forbid")
    match_id: int = Field(gt=0)
    kickoff_at: AwareDatetime
    available_at: AwareDatetime
    source: str = Field(min_length=3, max_length=200)
    home_id: int = Field(gt=0)
    away_id: int = Field(gt=0)
    home_goals: int = Field(ge=0, le=20)
    away_goals: int = Field(ge=0, le=20)
    observed_regime: Regime | None = None
    goal_events: list[GoalEvent] | None = Field(default=None, max_length=40)
    home_strength_pre: float | None = Field(default=None, ge=0, le=1)
    away_strength_pre: float | None = Field(default=None, ge=0, le=1)
    rating_source: str | None = None
    home_style: TacticalStyle | None = None
    away_style: TacticalStyle | None = None
    style_source: str | None = None

    @model_validator(mode="after")
    def validate_evidence(self):
        if self.home_id == self.away_id:
            raise ValueError("A team cannot play itself")
        if self.available_at < self.kickoff_at:
            raise ValueError("A completed result cannot be available before kickoff")
        if self.goal_events is not None:
            h = sum(1 for event in self.goal_events if event.side == "home")
            a = sum(1 for event in self.goal_events if event.side == "away")
            if (h, a) != (self.home_goals, self.away_goals):
                raise ValueError("Complete goal events must match final 90-minute score")
        return self


class BrainRequest(BaseModel):
    """All training data is supplied from existing, legally collected snapshots."""

    model_config = ConfigDict(extra="forbid")
    match_id: int = Field(gt=0)
    home_id: int = Field(gt=0)
    away_id: int = Field(gt=0)
    kickoff_at: AwareDatetime
    cutoff_at: AwareDatetime
    history: list[HistoricalGame] = Field(max_length=MAX_HISTORY_GAMES)
    home_strength_pre: float | None = Field(default=None, ge=0, le=1)
    away_strength_pre: float | None = Field(default=None, ge=0, le=1)
    rating_source: str | None = None
    home_style: TacticalStyle | None = None
    away_style: TacticalStyle | None = None
    style_source: str | None = None

    @model_validator(mode="after")
    def validate_target(self):
        if self.home_id == self.away_id:
            raise ValueError("The target teams must be different")
        if self.cutoff_at >= self.kickoff_at:
            raise ValueError("This service accepts only pre-kickoff predictions")
        ids = [m.match_id for m in self.history]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate historical match IDs are not allowed")
        return self


def _eligible(history: list[HistoricalGame], target: BrainRequest) -> list[HistoricalGame]:
    """Exclude future data using event AND publication timestamps."""
    valid = [
        m for m in history
        if m.match_id != target.match_id
        and m.kickoff_at < target.kickoff_at
        and m.available_at <= target.cutoff_at
    ]
    return sorted(valid, key=lambda m: (m.kickoff_at, m.match_id))


def _enough(matches: list[HistoricalGame], home_id: int, away_id: int) -> bool:
    counts: Counter[int] = Counter()
    for m in matches:
        counts[m.home_id] += 1
        counts[m.away_id] += 1
    return (
        len(matches) >= MIN_GLOBAL_GAMES
        and counts[home_id] >= MIN_TEAM_GAMES
        and counts[away_id] >= MIN_TEAM_GAMES
    )


def _bounded_exp(v: float) -> float:
    return exp(max(log(0.08), min(log(5.5), v)))


def _fit_goal_rates(
    matches: list[HistoricalGame], home_id: int, away_id: int
) -> tuple[float, float]:
    """Fit regularized home-advantage + per-team attack/defence Poisson rates.

    Fixed optimization settings are numerical regularization, not hand-picked
    open/closed scenario multipliers. They need temporal validation later.
    """
    teams = sorted({team for m in matches for team in (m.home_id, m.away_id)})
    appearances: Counter[int] = Counter()
    for m in matches:
        appearances[m.home_id] += 1
        appearances[m.away_id] += 1
    attack = {t: 0.0 for t in teams}
    defence = {t: 0.0 for t in teams}
    mean_goals = (
        sum(m.home_goals + m.away_goals for m in matches) / (2 * len(matches))
    )
    intercept = log(max(0.15, mean_goals))
    home_advantage = 0.0
    step = 0.06
    ridge = 0.08
    for _ in range(140):
        gradients_attack = dict.fromkeys(teams, 0.0)
        gradients_defence = dict.fromkeys(teams, 0.0)
        intercept_gradient = 0.0
        home_advantage_gradient = 0.0
        for m in matches:
            home_rate = _bounded_exp(
                intercept + home_advantage
                + attack[m.home_id] - defence[m.away_id]
            )
            away_rate = _bounded_exp(
                intercept + attack[m.away_id] - defence[m.home_id]
            )
            home_error = m.home_goals - home_rate
            away_error = m.away_goals - away_rate
            intercept_gradient += home_error + away_error
            home_advantage_gradient += home_error
            gradients_attack[m.home_id] += home_error
            gradients_attack[m.away_id] += away_error
            gradients_defence[m.away_id] -= home_error
            gradients_defence[m.home_id] -= away_error

        intercept += step * intercept_gradient / (2 * len(matches))
        home_advantage += step * (
            home_advantage_gradient / len(matches) - ridge * home_advantage
        )
        for team in teams:
            count = appearances[team]
            attack[team] += step * (
                gradients_attack[team] / count - ridge * attack[team]
            )
            defence[team] += step * (
                gradients_defence[team] / count - ridge * defence[team]
            )
        # Center team effects for identifiability.
        average_attack = sum(attack.values()) / len(teams)
        average_defence = sum(defence.values()) / len(teams)
        for team in teams:
            attack[team] -= average_attack
            defence[team] -= average_defence
        intercept += average_attack - average_defence

    return (
        _bounded_exp(
            intercept + home_advantage + attack[home_id] - defence[away_id]
        ),
        _bounded_exp(intercept + attack[away_id] - defence[home_id]),
    )


def _market_probabilities(home_rate: float, away_rate: float) -> dict[str, float]:
    """All result and goal markets derive from one normalized score matrix."""
    def poisson(rate: float, max_goal: int = 20) -> list[float]:
        values = [exp(-rate)]
        for goals in range(1, max_goal + 1):
            values.append(values[-1] * rate / goals)
        return values

    h, a = poisson(home_rate), poisson(away_rate)
    total_mass = sum(h) * sum(a)
    totals = {
        "home_win": 0.0, "draw": 0.0, "away_win": 0.0,
        "btts_yes": 0.0, "over_2_5": 0.0, "over_3_5": 0.0,
    }
    for i, p_h in enumerate(h):
        for j, p_a in enumerate(a):
            p = p_h * p_a / total_mass
            result = "home_win" if i > j else "away_win" if i < j else "draw"
            totals[result] += p
            if i and j:
                totals["btts_yes"] += p
            if i + j >= 3:
                totals["over_2_5"] += p
            if i + j >= 4:
                totals["over_3_5"] += p
    totals["btts_no"] = 1 - totals["btts_yes"]
    totals["under_2_5"] = 1 - totals["over_2_5"]
    totals["under_3_5"] = 1 - totals["over_3_5"]
    return {key: round(value, 4) for key, value in totals.items()}


def _comparable_matches(
    games: list[HistoricalGame], target: BrainRequest, side: GoalSide
) -> dict:
    """Evidence-only matching: same venue, similar sourced strength and style."""
    own_id = target.home_id if side == "home" else target.away_id
    opposing_strength = (
        target.away_strength_pre if side == "home" else target.home_strength_pre
    )
    opposing_style = target.away_style if side == "home" else target.home_style
    if opposing_strength is None or not target.rating_source:
        return {"status": "missing_opponent_strength", "match_ids": [], "count": 0}
    selected = []
    for game in reversed(games):
        if (game.home_id if side == "home" else game.away_id) != own_id:
            continue
        strength = (
            game.away_strength_pre if side == "home" else game.home_strength_pre
        )
        style = game.away_style if side == "home" else game.home_style
        if strength is None or not game.rating_source:
            continue
        if abs(strength - opposing_strength) > STRENGTH_DISTANCE_FOR_DISPLAY:
            continue
        if opposing_style is not None and target.style_source:
            if style is None or not game.style_source or style != opposing_style:
                continue
        selected.append(game.match_id)
    selected = selected[:10]
    return {
        "status": "descriptive_only" if selected else "no_verified_comparables",
        "match_ids": selected,
        "count": len(selected),
        "style_matched": bool(opposing_style and target.style_source),
        "influences_probability": False,
    }


def _windows(matches: list[HistoricalGame], target: BrainRequest) -> dict:
    """Descriptive only; never convert score timestamps into time-market P."""
    names = ("0-15", "16-30", "31-45+", "46-60", "61-75", "76-90+")
    counts = dict.fromkeys(names, 0)
    covered = 0
    for m in matches:
        if target.home_id not in (m.home_id, m.away_id) and target.away_id not in (
            m.home_id, m.away_id
        ):
            continue
        if m.goal_events is None:
            continue
        covered += 1
        for event in m.goal_events:
            minute = event.minute
            idx = (
                0 if minute <= 15 else 1 if minute <= 30
                else 2 if minute <= 45 else 3 if minute <= 60
                else 4 if minute <= 75 else 5
            )
            counts[names[idx]] += 1
    return {
        "status": "descriptive_only" if covered else "unavailable",
        "covered_matches": covered,
        "goal_counts": counts if covered else None,
        "time_market_probabilities": None,
    }


def analyze(target: BrainRequest) -> dict:
    """Train only from locally supplied pre-match data; decline missing evidence."""
    matches = _eligible(target.history, target)
    counts: Counter[int] = Counter()
    for m in matches:
        counts[m.home_id] += 1
        counts[m.away_id] += 1
    recent_home = [
        m.match_id for m in reversed(matches)
        if target.home_id in (m.home_id, m.away_id)
    ][:10]
    recent_away = [
        m.match_id for m in reversed(matches)
        if target.away_id in (m.home_id, m.away_id)
    ][:10]
    response = {
        "version": "ms-brain-v0.1",
        "source": "offline_snapshot_only",
        "cutoff_at": target.cutoff_at.isoformat(),
        "data": {
            "eligible_matches": len(matches),
            "home_sample": counts[target.home_id],
            "away_sample": counts[target.away_id],
            "last_ten_home_match_ids": recent_home,
            "last_ten_away_match_ids": recent_away,
        },
        "comparable_opponents": {
            "home": _comparable_matches(matches, target, "home"),
            "away": _comparable_matches(matches, target, "away"),
        },
        "goal_periods": _windows(matches, target),
        "unavailable_markets": [
            "first_team_to_score", "first_half_result", "more_goals_half",
            "player_markets", "shots_on_target_prediction",
        ],
        "reliability": {
            "level": "low",
            "r_upper_bound": 0.44,
            "calibrated": False,
            "reason": "No walk-forward out-of-sample probability calibration yet",
        },
        "is_betting_recommendation": False,
        "baseline": None,
        "conditional_scenarios": {"open": None, "closed": None},
    }
    if not _enough(matches, target.home_id, target.away_id):
        response["status"] = "insufficient_training_history"
        response["reason"] = (
            "At least 40 verified historical games and 6 per target team required"
        )
        return response

    home_rate, away_rate = _fit_goal_rates(matches, target.home_id, target.away_id)
    response["status"] = "exploratory_unvalidated"
    response["baseline"] = {
        "expected_goals_home": round(home_rate, 3),
        "expected_goals_away": round(away_rate, 3),
        "markets": _market_probabilities(home_rate, away_rate),
        "warning": "Exploratory fitted Poisson; not calibrated for wagering",
    }
    for regime in ("open", "closed"):
        subset = [m for m in matches if m.observed_regime == regime]
        if _enough(subset, target.home_id, target.away_id):
            home_regime, away_regime = _fit_goal_rates(
                subset, target.home_id, target.away_id
            )
            response["conditional_scenarios"][regime] = {
                "eligible_matches": len(subset),
                "markets": _market_probabilities(home_regime, away_regime),
                "expected_goals_home": round(home_regime, 3),
                "expected_goals_away": round(away_regime, 3),
                "warning": "Conditional only; regime likelihood not estimated",
            }
    return response
