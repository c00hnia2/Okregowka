"""Wspólny interfejs modeli predykcyjnych.

Każdy model przyjmuje chronologiczną ramkę meczów (format z `data_loader`)
i zwraca macierz prawdopodobieństw o kształcie (n, 3), której kolumny są
indeksowane wartością `Outcome`: [P(remis), P(gospodarz), P(gość)].
"""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from ml.outcomes import Outcome

Fixtures = Sequence[tuple[str, str]]
N_OUTCOMES = len(Outcome)


@runtime_checkable
class Predictor(Protocol):
    name: str

    def fit(self, matches: pd.DataFrame) -> "Predictor": ...

    def predict_proba(self, fixtures: Fixtures) -> np.ndarray: ...

    @property
    def known_teams(self) -> set[str]: ...


@runtime_checkable
class ScorePredictor(Predictor, Protocol):
    """Model przewidujący pełny rozkład wyników, a nie tylko 1X2."""

    def score_matrix(self, home: str, away: str) -> np.ndarray: ...


def align_classes(proba: np.ndarray, classes: Sequence[int]) -> np.ndarray:
    """Przekłada wynik `predict_proba` sklearn na kolumny w kolejności `Outcome`.

    Model mógł nie widzieć którejś klasy w treningu; wtedy dostaje ona 0.
    """
    aligned = np.zeros((proba.shape[0], N_OUTCOMES))
    for col, cls in enumerate(classes):
        aligned[:, int(cls)] = proba[:, col]
    return aligned
