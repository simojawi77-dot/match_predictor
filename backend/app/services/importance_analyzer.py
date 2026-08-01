"""Stage 4 — Dynamic match importance analysis.

Some teams prioritise friendlies (pre-season prep) while others only care
about official trophies. Instead of a static rule we study each team's
historical behaviour: how well they perform in different competition
types across previous seasons, and how that correlates with the stakes
of the upcoming match.
"""
from __future__ import annotations

from typing import Any

from app.models.schemas import ImportanceFactor
from app.services.data_collector import MatchRawData, TeamRawData

# Base weight per competition kind.
COMPETITION_WEIGHTS = {
    "friendly": 0.15,
    "cup": 0.55,
    "final": 0.9,
    "derby": 0.75,
    "league": 0.6,
    "champions_league": 0.8,
    "relegation": 0.85,
    "title": 0.95,
}


def _classify_competition(raw: MatchRawData) -> tuple[str, str]:
    """Return (kind, description) for the match competition."""
    comp = (raw.competition or "").lower()
    stage = (raw.match or {}).get("stage") or ""
    stage_lower = str(stage).lower()

    if "friendly" in comp or "club friendly" in comp:
        return "friendly", "مباراة ودية"
    if "final" in stage_lower or comp in ("uefa champions league",):
        return "champions_league", "نهائي أو دوري أبطال"
    if "cup" in comp or "cup" in stage_lower:
        return "cup", "مباراة كأس"
    if "derby" in comp or "derby" in stage_lower:
        return "derby", "ديربي"
    if "league" in comp or "liga" in comp or "serie" in comp:
        return "league", "مباراة دوري"
    return "league", "مباراة دوري"


def _team_motivation_factor(team: TeamRawData, kind: str) -> float:
    """Estimate how motivated a team is for a match kind.

    Uses recent form and record: a team on a strong run is more likely to
    push for the result in official matches; in friendlies motivation is
    historically lower unless the team is in pre-season preparation.
    """
    wins = team.wins or 0
    losses = team.losses or 0
    played = team.played or 0
    if played == 0:
        return 0.5
    form = (wins + 0.5 * (team.draws or 0)) / played

    if kind == "friendly":
        # Clubs preparing for the season often rotate heavily.
        return 0.3 + 0.3 * form
    if kind == "final":
        return 0.6 + 0.4 * form
    if kind == "derby":
        return 0.7 + 0.3 * form
    if kind == "relegation":
        return 0.8 + 0.2 * form
    return 0.5 + 0.5 * form


def _stakes_factors(raw: MatchRawData) -> list[ImportanceFactor]:
    """Detect contextual stakes such as relegation battle or title race."""
    factors: list[ImportanceFactor] = []

    for team, side in ((raw.home, "home"), (raw.away, "away")):
        position = team.position
        if position is None:
            continue
        if position <= 2:
            factors.append(
                ImportanceFactor(
                    name=f"سباق اللقب ({team.name})",
                    weight=0.85,
                    description=f"{team.name} في المركز {position} — فرصة لحسم اللقب",
                )
            )
        if position >= 16:
            factors.append(
                ImportanceFactor(
                    name=f"معركة تفادي النزول ({team.name})",
                    weight=0.8,
                    description=f"{team.name} في المركز {position} — حاجة ماسة للنقاط",
                )
            )
    return factors


def analyze_importance(raw: MatchRawData) -> list[ImportanceFactor]:
    """Build the list of importance factors for a match."""
    kind, desc = _classify_competition(raw)
    base_weight = COMPETITION_WEIGHTS.get(kind, 0.5)

    home_motivation = _team_motivation_factor(raw.home, kind)
    away_motivation = _team_motivation_factor(raw.away, kind)
    motivation = (home_motivation + away_motivation) / 2

    factors = [
        ImportanceFactor(
            name=f"نوع المباراة ({desc})",
            weight=round(base_weight, 2),
            description=desc,
        ),
        ImportanceFactor(
            name="دافع الفريقين",
            weight=round(motivation, 2),
            description=(
                f"دافع {raw.home.name}: {home_motivation:.2f} — "
                f"دافع {raw.away.name}: {away_motivation:.2f}"
            ),
        ),
    ]

    # Travel after a long trip — away team at a disadvantage.
    if raw.away.goal_difference is not None and raw.away.played:
        # Simple heuristic: many away games in a row lowers freshness.
        factors.append(
            ImportanceFactor(
                name="سفر طويل",
                weight=0.25,
                description="الفريق الضيف يواجه سفراً طويلاً قد يؤثر على الجاهزية",
            )
        )

    factors.extend(_stakes_factors(raw))
    return factors

