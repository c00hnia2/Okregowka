import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ml.artifact import ModelArtifact
from ml.markets import GoalMarkets, goal_markets
from ml.models.base import ScorePredictor
from ml.odds import Odds
from ml.outcomes import Outcome


@dataclass(frozen=True)
class Fixture:
    home: str
    away: str
    kickoff: datetime | None = None


@dataclass(frozen=True)
class MatchPrediction:
    fixture: Fixture
    p_home: float
    p_draw: float
    p_away: float
    goals: GoalMarkets | None = None  # tylko dla modeli przewidujących wynik (Dixon-Coles)

    @property
    def odds(self) -> Odds:
        return Odds.from_probabilities(self.p_home, self.p_draw, self.p_away)


def load_fixtures(path: Path) -> list[Fixture]:
    """Wczytuje terminarz z pliku JSON: {"matches": [{"home", "away", "kickoff"?}, ...]}."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        Fixture(
            home=m["home"],
            away=m["away"],
            kickoff=datetime.fromisoformat(m["kickoff"]) if m.get("kickoff") else None,
        )
        for m in data["matches"]
    ]


def predict_fixtures(
    artifact: ModelArtifact, fixtures: list[Fixture]
) -> tuple[list[MatchPrediction], list[str]]:
    """Zwraca predykcje oraz nazwy drużyn bez historii (dostały parametry średniej ligi)."""
    if not fixtures:
        return [], []

    known = artifact.predictor.known_teams
    unknown = sorted(
        {team for f in fixtures for team in (f.home, f.away) if team not in known}
    )
    predictor = artifact.predictor
    proba = predictor.predict_proba([(f.home, f.away) for f in fixtures])
    predictions = [
        MatchPrediction(
            fixture=fixture,
            p_home=float(row[Outcome.HOME_WIN]),
            p_draw=float(row[Outcome.DRAW]),
            p_away=float(row[Outcome.AWAY_WIN]),
            goals=(
                goal_markets(predictor.score_matrix(fixture.home, fixture.away))
                if isinstance(predictor, ScorePredictor)
                else None
            ),
        )
        for fixture, row in zip(fixtures, proba, strict=True)
    ]
    return predictions, unknown
