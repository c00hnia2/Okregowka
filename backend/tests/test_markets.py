import numpy as np
import pytest
from scipy.stats import poisson

from ml.markets import goal_markets, over_under


def _independent_matrix(lam: float, mu: float, max_goals: int = 15) -> np.ndarray:
    goals = np.arange(max_goals + 1)
    m = np.outer(poisson.pmf(goals, lam), poisson.pmf(goals, mu))
    return m / m.sum()


def test_expected_goals_match_poisson_means():
    markets = goal_markets(_independent_matrix(2.0, 1.5))
    assert markets.home_xg == pytest.approx(2.0, abs=1e-3)
    assert markets.away_xg == pytest.approx(1.5, abs=1e-3)
    assert markets.total_xg == pytest.approx(3.5, abs=1e-3)


def test_over_under_sums_to_one_and_matches_total_poisson():
    ou = over_under(_independent_matrix(2.0, 1.5), 3.5)
    assert ou.p_over + ou.p_under == pytest.approx(1)
    # Suma dwóch niezależnych Poissonów to Poisson(λ + μ).
    assert ou.p_under == pytest.approx(poisson.cdf(3, 3.5), abs=1e-6)


def test_over_probability_decreases_with_line():
    markets = goal_markets(_independent_matrix(2.4, 1.9))
    p = [ou.p_over for ou in markets.over_under]
    assert p == sorted(p, reverse=True)
    assert [ou.line for ou in markets.over_under] == [3.5, 4.5, 5.5]
