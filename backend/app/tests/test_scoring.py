"""Tests for the scoring engine (Stage 8)."""
from app.services.data_collector import MatchRawData, TeamRawData
from app.services.scoring import HOME_ADVANTAGE_POINTS, score_match


def _build_raw(
    home_wins=3,
    home_draws=1,
    home_losses=1,
    away_wins=2,
    away_draws=2,
    away_losses=1,
) -> MatchRawData:
    return MatchRawData(
        competition="Premier League",
        home=TeamRawData(
            name="Home FC",
            played=5,
            wins=home_wins,
            draws=home_draws,
            losses=home_losses,
            goals_for=9,
            goals_against=4,
            position=2,
        ),
        away=TeamRawData(
            name="Away FC",
            played=5,
            wins=away_wins,
            draws=away_draws,
            losses=away_losses,
            goals_for=6,
            goals_against=5,
            position=10,
        ),
    )


def test_home_advantage_is_added():
    raw = _build_raw()
    result = score_match(raw)
    assert result.home_score > result.away_score
    assert any(f.name == "أفضلية الأرض" for f in result.factors)
    home_advantage = next(f for f in result.factors if f.name == "أفضلية الأرض")
    assert home_advantage.value == HOME_ADVANTAGE_POINTS


def test_stronger_home_scores_higher():
    raw = _build_raw(home_wins=5, away_wins=0, away_losses=5)
    result = score_match(raw)
    assert result.home_score > result.away_score


def test_injuries_add_penalty():
    raw = _build_raw()
    raw.home.injuries = [
        {
            "player": "Star Player",
            "type": "injury",
            "severity": "out",
            "position": "Attacker",
        }
    ]
    result = score_match(raw)
    penalty = next(
        (f for f in result.factors if f.name == "الغيابات (إصابات وإيقافات)"),
        None,
    )
    assert penalty is not None
    assert penalty.value < 0


def test_fatigue_adds_penalty():
    raw = _build_raw()
    # Confirmed five-match minutes are needed to infer fatigue.
    raw.home.players = [{"name": "Starter", "minutes_last_5": 420}]
    result = score_match(raw)
    fatigue = next((f for f in result.factors if f.name == "إرهاق اللاعبين"), None)
    assert fatigue is not None
    assert fatigue.value < 0


def test_missing_minutes_do_not_invent_a_fatigue_penalty():
    raw = _build_raw()
    raw.home.played = 10
    raw.home.players = []
    result = score_match(raw)
    assert not any(f.name == "إرهاق اللاعبين" for f in result.factors)


def test_importance_label_alone_does_not_change_points():
    raw = _build_raw()
    raw.competition = "Domestic Cup"
    cup = score_match(raw)
    raw.competition = "Premier League"
    league = score_match(raw)
    assert cup.home_score == league.home_score
    assert cup.away_score == league.away_score
