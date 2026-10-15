"""Modele uczone na cechach inżynierskich z `ml.features` (forma, EMA, H2H...)."""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.data_loader import RESULT
from ml.features import (
    AWAY_ID,
    FEATURE_COLUMNS,
    HOME_ID,
    STATE_FEATURE_COLUMNS,
    LeagueState,
    TeamEncoding,
    build_feature_matrix,
    compute_state_features,
)
from ml.models.base import Fixtures, align_classes

UNKNOWN_TEAM_ID = -1


class LogisticFeaturesModel:
    """Wielomianowa regresja logistyczna na cechach stanu ligi (bez ID drużyn)."""

    name = "logistic_regression"

    def __init__(self, C: float = 1.0) -> None:
        self.C = C
        self.state = LeagueState()
        self._pipeline: Pipeline = make_pipeline(
            StandardScaler(), LogisticRegression(C=C, max_iter=2000)
        )

    def fit(self, matches: pd.DataFrame) -> "LogisticFeaturesModel":
        features, self.state = compute_state_features(matches)
        self._pipeline.fit(features[STATE_FEATURE_COLUMNS], matches[RESULT])
        return self

    def predict_proba(self, fixtures: Fixtures) -> np.ndarray:
        rows = [self.state.features_for(home, away) for home, away in fixtures]
        X = pd.DataFrame(rows)[STATE_FEATURE_COLUMNS]
        return align_classes(self._pipeline.predict_proba(X), self._pipeline.classes_)

    @property
    def known_teams(self) -> set[str]:
        return set(self.state.teams)


class RandomForestModel:
    """Dotychczasowy model: Random Forest z ID drużyn i liniowo rosnącymi wagami meczów."""

    name = "random_forest"

    def __init__(
        self,
        n_estimators: int = 150,
        max_depth: int = 7,
        min_sample_weight: float = 0.2,
        random_state: int = 42,
    ) -> None:
        self.min_sample_weight = min_sample_weight
        self.state = LeagueState()
        self.encoding = TeamEncoding(home_ids={}, away_ids={})
        self._model = RandomForestClassifier(
            n_estimators=n_estimators, max_depth=max_depth, random_state=random_state
        )

    def fit(self, matches: pd.DataFrame) -> "RandomForestModel":
        self.encoding = TeamEncoding.fit(matches)
        X, self.state = build_feature_matrix(matches, self.encoding)
        weights = np.linspace(self.min_sample_weight, 1.0, num=len(X))
        self._model.fit(X, matches[RESULT], sample_weight=weights)
        return self

    def predict_proba(self, fixtures: Fixtures) -> np.ndarray:
        rows = [
            {
                HOME_ID: self.encoding.home_ids.get(home, UNKNOWN_TEAM_ID),
                AWAY_ID: self.encoding.away_ids.get(away, UNKNOWN_TEAM_ID),
                **self.state.features_for(home, away),
            }
            for home, away in fixtures
        ]
        X = pd.DataFrame(rows)[FEATURE_COLUMNS]
        return align_classes(self._model.predict_proba(X), self._model.classes_)

    @property
    def known_teams(self) -> set[str]:
        return set(self.state.teams)

    @property
    def feature_importances(self) -> pd.Series:
        return pd.Series(self._model.feature_importances_, index=FEATURE_COLUMNS)
