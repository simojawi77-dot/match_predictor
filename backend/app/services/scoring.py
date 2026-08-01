"""Stage 8 — Weighted scoring system.

Every collected factor is translated into points for the home and away
team. The final score delta drives the probability calculation.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.models.schemas import Factor
from app.services.data_collector import MatchRawData, TeamRawData
from app.services.injury_analyzer import total_injury_penalty
from app.services.importance_analyzer import analyze_importance
from app.services.player_analyzer import team_fatigue_score


@dataclass
class ScoreResult:
    """Result of the scoring engine for one match."""

    home_score: float = 0.0
    away_score: float = 0.0
    factors: list[Factor] = field(default_factory=list)

    def add_factor(
        self,
        name: str,
        value: float,
        impact: str,
        description: str,
        home_side: bool = True,
    ) -> None:
        """Register a factor and apply it to the relevant team."""
        if home_side:
            self.home_score += value
        else:
            self.away_score += value
        self.factors.append(
            Factor(
                name=name,
                value=round(value, 2),
                impact=impact,  # type: ignore[arg-type]
                description=description,
            )
        )


# ---------------------------------------------------------------------------
# Scoring rules (documented constants)
# ---------------------------------------------------------------------------
HOME_ADVANTAGE_POINTS = 10.0
KEY_PLAYER_OUT_PENALTY = -15.0
FATIGUE_PENALTY = -10.0
FORM_POINT_PER_WIN = 2.0
FORM_POINT_PER_DRAW = 0.5
ATTACK_POINTS_PER_GOAL = 0.8
DEFENCE_PENALTY_PER_GOAL = -0.6
POSITION_BONUS_TOP = 8.0
POSITION_PENALTY_BOTTOM = -6.0


def _team_strength_points(team: TeamRawData, is_home: bool) -> tuple[float, list[Factor]]:
    """Compute points derived from team form, attack and defence."""
    points = 0.0
    factors: list[Factor] = []
    wins = team.wins or 0
    draws = team.draws or 0
    losses = team.losses or 0
    played = team.played or 0

    if played > 0:
        form = (wins * FORM_POINT_PER_WIN) + (draws * FORM_POINT_PER_DRAW) - (losses * 1.5)
        points += form
        factors.append(
            Factor(
                name="الفورم الحالي",
                value=round(form, 2),
                impact="positive" if form >= 0 else "negative",
                description=(
                    f"{team.name}: {wins} فوز، {draws} تعادل، {losses} خسارة "
                    f"في آخر {played} مباريات"
                ),
            )
        )

    attack = (team.goals_for or 0) * ATTACK_POINTS_PER_GOAL
    defence = (team.goals_against or 0) * DEFENCE_PENALTY_PER_GOAL
    points += attack + defence
    factors.append(
        Factor(
            name="القوة الهجومية",
            value=round(attack, 2),
            impact="positive" if attack >= 0 else "negative",
            description=f"{team.name} سجل {team.goals_for or 0} هدفاً في آخر {played} مباريات",
        )
    )
    factors.append(
        Factor(
            name="الصلابة الدفاعية",
            value=round(defence, 2),
            impact="positive" if defence >= 0 else "negative",
            description=f"{team.name} استقبل {team.goals_against or 0} هدفاً",
        )
    )

    # League position bonus/penalty.
    if team.position is not None:
        if team.position <= 4:
            points += POSITION_BONUS_TOP
            factors.append(
                Factor(
                    name="مركز متقدم",
                    value=POSITION_BONUS_TOP,
                    impact="positive",
                    description=f"{team.name} في المركز {team.position}",
                )
            )
        elif team.position >= 16:
            points += POSITION_PENALTY_BOTTOM
            factors.append(
                Factor(
                    name="مركز متأخر",
                    value=POSITION_PENALTY_BOTTOM,
                    impact="negative",
                    description=f"{team.name} في المركز {team.position}",
                )
            )
    return points, factors


def score_match(raw: MatchRawData) -> ScoreResult:
    """Run the full scoring pipeline and return per-team points + factors."""
    result = ScoreResult()

    # 1) Home advantage.
    result.add_factor(
        "أفضلية الأرض",
        HOME_ADVANTAGE_POINTS,
        "positive",
        f"{raw.home.name} يلعب على أرضه ووسط جمهوره",
        home_side=True,
    )

    # 2) Team strength (form, attack, defence, position).
    home_pts, home_factors = _team_strength_points(raw.home, True)
    away_pts, away_factors = _team_strength_points(raw.away, False)
    result.home_score += home_pts
    result.away_score += away_pts
    result.factors.extend(home_factors)
    result.factors.extend(away_factors)

    # 3) Injuries.
    home_injury = total_injury_penalty(raw.home)
    away_injury = total_injury_penalty(raw.away)
    if home_injury:
        result.add_factor(
            "الغيابات (إصابات وإيقافات)",
            KEY_PLAYER_OUT_PENALTY * home_injury,
            "negative",
            f"{raw.home.name} لديه غيابات مؤثرة (تأثير {home_injury:.2f})",
            home_side=True,
        )
    if away_injury:
        result.add_factor(
            "الغيابات (إصابات وإيقافات)",
            KEY_PLAYER_OUT_PENALTY * away_injury,
            "negative",
            f"{raw.away.name} لديه غيابات مؤثرة (تأثير {away_injury:.2f})",
            home_side=False,
        )

    # 4) Fatigue.
    home_fatigue = team_fatigue_score(raw.home)
    away_fatigue = team_fatigue_score(raw.away)
    if home_fatigue >= 0.6:
        result.add_factor(
            "إرهاق اللاعبين",
            FATIGUE_PENALTY * home_fatigue,
            "negative",
            f"إرهاق {raw.home.name} مرتفع ({home_fatigue:.2f})",
            home_side=True,
        )
    if away_fatigue >= 0.6:
        result.add_factor(
            "إرهاق اللاعبين",
            FATIGUE_PENALTY * away_fatigue,
            "negative",
            f"إرهاق {raw.away.name} مرتفع ({away_fatigue:.2f})",
            home_side=False,
        )

    # 5) Importance factors — converted to points (scaled).
    for imp in analyze_importance(raw):
        weight = imp.weight
        # Bigger importance boosts the favourite slightly.
        home_bonus = weight * 4.0
        away_bonus = weight * 2.0
        result.add_factor(
            imp.name,
            home_bonus,
            "positive" if weight >= 0.5 else "neutral",
            imp.description,
            home_side=True,
        )
        result.add_factor(
            imp.name,
            away_bonus,
            "neutral",
            imp.description,
            home_side=False,
        )

    # 6) External conditions.
    if raw.away.goal_difference is not None and raw.away.goal_difference < 0:
        result.add_factor(
            "الظروف الخارجية",
            -3.0,
            "negative",
            f"{raw.away.name} يعاني خارج أرضه مؤخراً",
            home_side=False,
        )

    return result

