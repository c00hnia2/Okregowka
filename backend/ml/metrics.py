"""Metryki jakości prawdopodobieństw 1X2.

Macierz `proba` ma kolumny w kolejności `Outcome`: [remis, gospodarz, gość].
"""

import numpy as np
import pandas as pd

from ml.outcomes import Outcome

_EPS = 1e-15

# Kolejność porządkowa wyników dla RPS: 1 → X → 2.
_ORDINAL = [Outcome.HOME_WIN, Outcome.DRAW, Outcome.AWAY_WIN]


def _one_hot(actual: np.ndarray) -> np.ndarray:
    return np.eye(len(Outcome))[np.asarray(actual, dtype=int)]


def ranked_probability_score(proba: np.ndarray, actual: np.ndarray) -> float:
    """RPS (Epstein, 1969): karze bardziej za błąd „1 zamiast 2” niż „1 zamiast X”.

    Zakres 0 (idealnie) – 1. Standardowa metryka dla rynku 1X2.
    """
    p = np.asarray(proba)[:, _ORDINAL]
    o = _one_hot(actual)[:, _ORDINAL]
    cum_diff = np.cumsum(p - o, axis=1)[:, :-1]
    return float(np.mean(np.sum(cum_diff**2, axis=1) / (len(_ORDINAL) - 1)))


def log_loss(proba: np.ndarray, actual: np.ndarray) -> float:
    p = np.clip(np.asarray(proba), _EPS, 1)
    return float(-np.mean(np.log(np.sum(p * _one_hot(actual), axis=1))))


def brier_score(proba: np.ndarray, actual: np.ndarray) -> float:
    """Wieloklasowy Brier score (suma po klasach), zakres 0–2."""
    return float(np.mean(np.sum((np.asarray(proba) - _one_hot(actual)) ** 2, axis=1)))


def accuracy(proba: np.ndarray, actual: np.ndarray) -> float:
    return float(np.mean(np.argmax(proba, axis=1) == np.asarray(actual)))


def score_all(proba: np.ndarray, actual: np.ndarray) -> dict[str, float]:
    return {
        "rps": ranked_probability_score(proba, actual),
        "log_loss": log_loss(proba, actual),
        "brier": brier_score(proba, actual),
        "accuracy": accuracy(proba, actual),
    }


def calibration_table(proba: np.ndarray, actual: np.ndarray, bins: int = 8) -> pd.DataFrame:
    """Tabela kalibracji (one-vs-rest): średnie przewidywane p vs obserwowana częstość."""
    p = np.asarray(proba).ravel()
    hit = _one_hot(actual).ravel()
    edges = np.linspace(0, 1, bins + 1)
    bucket = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    df = pd.DataFrame({"bucket": bucket, "predicted": p, "observed": hit})
    table = df.groupby("bucket").agg(
        predicted=("predicted", "mean"), observed=("observed", "mean"), count=("observed", "size")
    )
    return table.reset_index(drop=True)


def expected_calibration_error(proba: np.ndarray, actual: np.ndarray, bins: int = 8) -> float:
    table = calibration_table(proba, actual, bins)
    weights = table["count"] / table["count"].sum()
    return float((weights * (table["predicted"] - table["observed"]).abs()).sum())
