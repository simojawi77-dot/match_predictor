"""Pydantic DTOs used across the API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Matches
# ---------------------------------------------------------------------------
class TeamInfo(BaseModel):
    id: Optional[int] = None
    name: str
    short_name: Optional[str] = None
    tla: Optional[str] = None
    crest: Optional[str] = None


class MatchScore(BaseModel):
    winner: Optional[str] = None
    duration: Optional[str] = None
    full_time: Optional[dict[str, int | None]] = None
    half_time: Optional[dict[str, int | None]] = None


class Match(BaseModel):
    id: int
    provider: Literal["football_data", "api_football"] = "football_data"
    competition: Optional[str] = None
    competition_code: Optional[str] = None
    season: Optional[str] = None
    utc_date: Optional[datetime] = None
    status: Optional[str] = None
    matchday: Optional[int] = None
    stage: Optional[str] = None
    home_team: Optional[TeamInfo] = None
    away_team: Optional[TeamInfo] = None
    score: Optional[MatchScore] = None


class MatchListResponse(BaseModel):
    count: int
    matches: list[Match]
    source: Literal["api", "cache", "mock"] = "api"
    provider: Literal["football_data", "api_football"] = "football_data"


# ---------------------------------------------------------------------------
# News
# ---------------------------------------------------------------------------
class NewsCategory(BaseModel):
    label: str
    confidence: float = Field(ge=0, le=1)


class NewsItem(BaseModel):
    title: str
    source: str
    published_at: Optional[datetime] = None
    url: Optional[str] = None
    category: Literal["confirmed", "doubtful", "fake"] = "doubtful"
    category_label: str = "مشكوك فيه"
    confidence: float = Field(ge=0, le=1)
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
class Factor(BaseModel):
    name: str
    value: float
    impact: Literal["positive", "negative", "neutral"] = "neutral"
    description: str


class TeamStrength(BaseModel):
    team: str
    form_points: float = 0.0
    attack_rating: float = 0.0
    defence_rating: float = 0.0
    position: Optional[int] = None
    home_advantage: float = 0.0


class CoachProfile(BaseModel):
    name: str
    style: str = "غير معروف"
    tactical_flexibility: float = 0.5
    big_match_rating: float = 0.5
    home_rating: float = 0.5
    away_rating: float = 0.5


class PlayerCondition(BaseModel):
    name: str
    position: Optional[str] = None
    minutes_last_5: int = 0
    fatigue: float = Field(ge=0, le=1)
    days_rest: int = 0
    performance: float = Field(ge=0, le=1)


class InjuryItem(BaseModel):
    player: str
    type: str = "injury"
    severity: str = "unknown"
    expected_return: Optional[str] = None
    impact_score: float = 0.0


class ImportanceFactor(BaseModel):
    name: str
    weight: float = 0.0
    description: str = ""


class WeatherInfo(BaseModel):
    temperature: Optional[float] = None
    condition: Optional[str] = None
    wind: Optional[str] = None


class ConditionsAnalysis(BaseModel):
    weather: Optional[WeatherInfo] = None
    attendance: Optional[int] = None
    travel_distance: Optional[int] = None
    referee: Optional[str] = None
    notes: list[str] = Field(default_factory=list)


class MatchAnalysisResult(BaseModel):
    match_id: int
    home_team: str
    away_team: str
    competition: Optional[str] = None
    summary: str
    home_win_probability: float = Field(ge=0, le=100)
    draw_probability: float = Field(ge=0, le=100)
    away_win_probability: float = Field(ge=0, le=100)
    predicted_score: str
    confidence: float = Field(ge=0, le=1)
    level: Literal["high", "medium", "low"]
    factors: list[Factor] = Field(default_factory=list)
    news: list[NewsItem] = Field(default_factory=list)
    injuries: list[InjuryItem] = Field(default_factory=list)
    importance: list[ImportanceFactor] = Field(default_factory=list)
    strengths: list[TeamStrength] = Field(default_factory=list)
    coaches: list[CoachProfile] = Field(default_factory=list)
    conditions: Optional[ConditionsAnalysis] = None
    positive_factors: list[str] = Field(default_factory=list)
    negative_factors: list[str] = Field(default_factory=list)
    reason: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)

