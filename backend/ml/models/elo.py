"""Ranking Elo z przewagą własnego boiska i regresją do średniej między sezonami.

Prawdopodobieństwa 1/X/2 wyznacza regresja logistyczna dopasowana do różnicy
rankingów sprzed meczu, dzięki czemu model uczy się także częstości remisów.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from ml.data_loader import AWAY_GOALS, AWAY_TEAM, HOME_GOALS, HOME_TEAM, RESULT, SEASON
from ml.models.base import Fixtures, align_classes
from ml.outcomes import Outcome

_SCORE = {Outcome.HOME_WIN: 1.0, Outcome.DRAW: 0.5, Outcome.AWAY_WIN: 0.0}


def goal_difference_multiplier(goal_diff: int) -> float:
    """Mnożnik zmiany rankingu wg World Football Elo Ratings."""
    gd = abs(goal_diff)
    if gd <= 1:
        return 1.0
    if gd == 2:
        return 1.5
    return (11 + gd) / 8


class EloModel:
    name = "elo"

    def __init__(
        self,
        k: float = 25.0,
        home_advantage: float = 60.0,
        season_regression: float = 1 / 3,
        initial_rating: float = 1500.0,
    ) -> None:
        self.k = k
        self.home_advantage = home_advantage
        self.season_regression = season_regression
        self.initial_rating = initial_rating
        self.ratings: dict[str, float] = {}
        self._link = LogisticRegression(max_iter=1000)

    def expected_home_score(self, home: str, away: str) -> float:
        return 1 / (1 + 10 ** (-self.rating_diff(home, away) / 400))

    def rating_diff(self, home: str, away: str) -> float:
        rh = self.ratings.get(home, self.initial_rating)
        ra = self.ratings.get(away, self.initial_rating)
        return rh + self.home_advantage - ra

    def _regress_to_mean(self) -> None:
        for team, rating in self.ratings.items():
            self.ratings[team] = self.initial_rating + (rating - self.initial_rating) * (
                1 - self.season_regression
            )

    def update(self, home: str, away: str, home_goals: int, away_goals: int) -> None:
        outcome = Outcome.from_score(home_goals, away_goals)
        delta = (
            self.k
            * goal_difference_multiplier(home_goals - away_goals)
            * (_SCORE[outcome] - self.expected_home_score(home, away))
        )
        self.ratings[home] = self.ratings.get(home, self.initial_rating) + delta
        self.ratings[away] = self.ratings.get(away, self.initial_rating) - delta

    def fit(self, matches: pd.DataFrame) -> "EloModel":
        self.ratings = {}
        diffs: list[float] = []
        season = None
        for s, home, away, hg, ag in zip(
            matches[SEASON], matches[HOME_TEAM], matches[AWAY_TEAM],
            matches[HOME_GOALS], matches[AWAY_GOALS], strict=True,
        ):
            if season is not None and s != season:
                self._regress_to_mean()
            season = s
            diffs.append(self.rating_diff(home, away))
            self.update(home, away, int(hg), int(ag))

        self._link.fit(self._link_features(diffs), matches[RESULT])
        return self

    @staticmethod
    def _link_features(diffs: list[float]) -> np.ndarray:
        return np.asarray(diffs, dtype=float).reshape(-1, 1) / 400

    def predict_proba(self, fixtures: Fixtures) -> np.ndarray:
        diffs = [self.rating_diff(home, away) for home, away in fixtures]
        proba = self._link.predict_proba(self._link_features(diffs))
        return align_classes(proba, self._link.classes_)

    @property
    def known_teams(self) -> set[str]:
        return set(self.ratings)

    def table(self) -> pd.DataFrame:
        return (
            pd.Series(self.ratings, name="elo")
            .sort_values(ascending=False)
            .rename_axis("team")
            .reset_index()
        )
