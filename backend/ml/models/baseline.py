import numpy as np
import pandas as pd

from ml.data_loader import AWAY_TEAM, HOME_TEAM, RESULT
from ml.models.base import N_OUTCOMES, Fixtures


class FrequencyBaseline:
    """Punkt odniesienia: częstości 1/X/2 w danych treningowych, niezależnie od drużyn."""

    name = "baseline"

    def __init__(self) -> None:
        self._proba = np.full(N_OUTCOMES, 1 / N_OUTCOMES)
        self._teams: set[str] = set()

    def fit(self, matches: pd.DataFrame) -> "FrequencyBaseline":
        counts = matches[RESULT].value_counts().reindex(range(N_OUTCOMES), fill_value=0)
        self._proba = (counts / counts.sum()).to_numpy()
        self._teams = set(matches[HOME_TEAM]) | set(matches[AWAY_TEAM])
        return self

    def predict_proba(self, fixtures: Fixtures) -> np.ndarray:
        return np.tile(self._proba, (len(fixtures), 1))

    @property
    def known_teams(self) -> set[str]:
        return self._teams
