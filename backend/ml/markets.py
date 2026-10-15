"""Rynki bramkowe wyliczane z macierzy wyników P[x, y] (x – gole gospodarza, y – gościa)."""

from dataclasses import dataclass

import numpy as np

from ml.odds import fair_odds

# Linie dobrane do ligi ze średnią ~4.3 gola na mecz; przy 1.5/2.5 „over” wypada w 94%/81% meczów.
DEFAULT_GOAL_LINES = (3.5, 4.5, 5.5)


@dataclass(frozen=True)
class OverUnder:
    line: float
    p_over: float
    p_under: float

    @property
    def odds_over(self) -> float | None:
        return fair_odds(self.p_over)

    @property
    def odds_under(self) -> float | None:
        return fair_odds(self.p_under)


@dataclass(frozen=True)
class GoalMarkets:
    home_xg: float
    away_xg: float
    over_under: tuple[OverUnder, ...]

    @property
    def total_xg(self) -> float:
        return self.home_xg + self.away_xg


def over_under(matrix: np.ndarray, line: float) -> OverUnder:
    """Linie połówkowe (1.5, 2.5...) nie mają zwrotu stawki, więc P(over) + P(under) = 1."""
    goals = np.arange(matrix.shape[0])
    totals = np.add.outer(goals, goals)
    p_over = float(matrix[totals > line].sum())
    return OverUnder(line=line, p_over=p_over, p_under=1 - p_over)


def goal_markets(
    matrix: np.ndarray, lines: tuple[float, ...] = DEFAULT_GOAL_LINES
) -> GoalMarkets:
    goals = np.arange(matrix.shape[0])
    return GoalMarkets(
        home_xg=float(goals @ matrix.sum(axis=1)),
        away_xg=float(goals @ matrix.sum(axis=0)),
        over_under=tuple(over_under(matrix, line) for line in lines),
    )
