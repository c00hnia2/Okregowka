"""Model Dixona-Colesa (1997) z wykładniczym wygasaniem wagi starych meczów.

Gole gospodarza ~ Poisson(λ), gole gościa ~ Poisson(μ):
    λ = exp(atak_gosp + obrona_gosc + przewaga_boiska)
    μ = exp(atak_gosc + obrona_gosp)
Korekta τ(x, y; ρ) poprawia prawdopodobieństwa wyników 0:0, 1:0, 0:1 i 1:1,
które czysty Poisson modeluje słabo.

Waga meczu: w = exp(-ξ · (T − t)), gdzie t to numer meczu w chronologii,
a ξ = ln2 / half_life. Drużyna bez historii dostaje parametry średniej ligi (0).
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import poisson

from ml.data_loader import AWAY_GOALS, AWAY_TEAM, HOME_GOALS, HOME_TEAM
from ml.models.base import N_OUTCOMES, Fixtures
from ml.outcomes import Outcome

_TAU_FLOOR = 1e-10


def _tau(x: np.ndarray, y: np.ndarray, lam: np.ndarray, mu: np.ndarray, rho: float) -> np.ndarray:
    tau = np.ones_like(lam)
    m = (x == 0) & (y == 0)
    tau[m] = 1 - lam[m] * mu[m] * rho
    m = (x == 0) & (y == 1)
    tau[m] = 1 + lam[m] * rho
    m = (x == 1) & (y == 0)
    tau[m] = 1 + mu[m] * rho
    m = (x == 1) & (y == 1)
    tau[m] = 1 - rho
    return tau


class DixonColesModel:
    name = "dixon_coles"

    def __init__(self, half_life: float | None = 120.0, max_goals: int = 10) -> None:
        """
        half_life: liczba meczów (w chronologii całej ligi), po której waga meczu
                   spada o połowę. None wyłącza wygasanie.
        """
        self.half_life = half_life
        self.max_goals = max_goals
        self.attack: dict[str, float] = {}
        self.defence: dict[str, float] = {}
        self.home_advantage = 0.0
        self.rho = 0.0
        self.converged = False

    def _weights(self, n: int) -> np.ndarray:
        if self.half_life is None:
            return np.ones(n)
        xi = np.log(2) / self.half_life
        age = (n - 1) - np.arange(n)
        return np.exp(-xi * age)

    def fit(self, matches: pd.DataFrame) -> "DixonColesModel":
        teams = sorted(set(matches[HOME_TEAM]) | set(matches[AWAY_TEAM]))
        index = {team: i for i, team in enumerate(teams)}
        n_teams = len(teams)

        h = matches[HOME_TEAM].map(index).to_numpy()
        a = matches[AWAY_TEAM].map(index).to_numpy()
        x = matches[HOME_GOALS].to_numpy(dtype=float)
        y = matches[AWAY_GOALS].to_numpy(dtype=float)
        w = self._weights(len(matches))
        log_fact = gammaln(x + 1) + gammaln(y + 1)

        def unpack(params: np.ndarray):
            # Suma parametrów ataku = 0 usuwa nieidentyfikowalność modelu.
            attack = np.append(params[: n_teams - 1], -params[: n_teams - 1].sum())
            defence = params[n_teams - 1 : 2 * n_teams - 1]
            return attack, defence, params[2 * n_teams - 1], params[2 * n_teams]

        def negative_log_likelihood(params: np.ndarray) -> float:
            attack, defence, home_adv, rho = unpack(params)
            lam = np.exp(attack[h] + defence[a] + home_adv)
            mu = np.exp(attack[a] + defence[h])
            ll = (
                x * np.log(lam) - lam + y * np.log(mu) - mu - log_fact
                + np.log(np.clip(_tau(x, y, lam, mu, rho), _TAU_FLOOR, None))
            )
            return -float((w * ll).sum())

        x0 = np.zeros(2 * n_teams + 1)
        x0[2 * n_teams - 1] = 0.25
        bounds = [(-3, 3)] * (2 * n_teams - 1) + [(-1, 2), (-0.5, 0.5)]
        result = minimize(negative_log_likelihood, x0, method="L-BFGS-B", bounds=bounds)

        attack, defence, self.home_advantage, self.rho = unpack(result.x)
        self.attack = dict(zip(teams, attack.tolist(), strict=True))
        self.defence = dict(zip(teams, defence.tolist(), strict=True))
        self.converged = bool(result.success)
        return self

    def expected_goals(self, home: str, away: str) -> tuple[float, float]:
        lam = np.exp(
            self.attack.get(home, 0.0) + self.defence.get(away, 0.0) + self.home_advantage
        )
        mu = np.exp(self.attack.get(away, 0.0) + self.defence.get(home, 0.0))
        return float(lam), float(mu)

    def score_matrix(self, home: str, away: str) -> np.ndarray:
        """P[x, y] = prawdopodobieństwo wyniku x:y."""
        lam, mu = self.expected_goals(home, away)
        goals = np.arange(self.max_goals + 1)
        matrix = np.outer(poisson.pmf(goals, lam), poisson.pmf(goals, mu))
        matrix[0, 0] *= 1 - lam * mu * self.rho
        matrix[0, 1] *= 1 + lam * self.rho
        matrix[1, 0] *= 1 + mu * self.rho
        matrix[1, 1] *= 1 - self.rho
        matrix = np.clip(matrix, 0, None)
        return matrix / matrix.sum()

    def predict_proba(self, fixtures: Fixtures) -> np.ndarray:
        proba = np.zeros((len(fixtures), N_OUTCOMES))
        for i, (home, away) in enumerate(fixtures):
            m = self.score_matrix(home, away)
            proba[i, Outcome.HOME_WIN] = np.tril(m, -1).sum()
            proba[i, Outcome.DRAW] = np.trace(m)
            proba[i, Outcome.AWAY_WIN] = np.triu(m, 1).sum()
        return proba

    @property
    def known_teams(self) -> set[str]:
        return set(self.attack)

    def team_strengths(self) -> pd.DataFrame:
        return (
            pd.DataFrame({"attack": self.attack, "defence": self.defence})
            .rename_axis("team")
            .reset_index()
            .sort_values("attack", ascending=False)
            .reset_index(drop=True)
        )
