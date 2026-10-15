"""Inżynieria cech.

Stan ligi (`LeagueState`) jest aktualizowany mecz po meczu. Cechy danego meczu
liczone są wyłącznie z meczów rozegranych wcześniej, co wyklucza wyciek danych
z przyszłości. Ten sam obiekt stanu służy do predykcji nadchodzących meczów.
"""

from dataclasses import dataclass, field

import pandas as pd

from ml.data_loader import AWAY_GOALS, AWAY_TEAM, HOME_GOALS, HOME_TEAM, SEASON
from ml.outcomes import Outcome

EMA_ALPHA = 0.3
FORM_WINDOW = 5
NEUTRAL_H2H_POINTS = 1.0

HOME_ID = "Gospodarz_ID"
AWAY_ID = "Gosc_ID"

# Kolejność kolumn wpływa na wynik Random Forest (losowanie cech po indeksie).
FEATURE_COLUMNS = [
    HOME_ID,
    AWAY_ID,
    "Forma_Gosp",
    "Forma_Gosc",
    "Atak_Dom",
    "Obrona_Dom",
    "Atak_Wyjazd",
    "Obrona_Wyjazd",
    "Czyste_Konta_Dom",
    "Czyste_Konta_Wyjazd",
    "Punkty_Sezon_Gosp",
    "Punkty_Sezon_Gosc",
    "Bilans_5_Gosp",
    "Bilans_5_Gosc",
    "H2H_Gosp",
]

# Cechy opisujące stan ligi, bez identyfikatorów drużyn.
STATE_FEATURE_COLUMNS = FEATURE_COLUMNS[2:]


class UnknownTeamError(KeyError):
    pass


@dataclass
class VenueStats:
    """Statystyki drużyny w meczach u siebie albo na wyjeździe."""

    ema_scored: float
    ema_conceded: float
    matches: int = 0
    clean_sheets: int = 0

    @property
    def clean_sheet_ratio(self) -> float:
        return self.clean_sheets / self.matches if self.matches > 0 else 0.0

    def record(self, scored: int, conceded: int, alpha: float) -> None:
        if self.matches == 0:
            self.ema_scored = float(scored)
            self.ema_conceded = float(conceded)
        else:
            self.ema_scored = scored * alpha + self.ema_scored * (1 - alpha)
            self.ema_conceded = conceded * alpha + self.ema_conceded * (1 - alpha)
        if conceded == 0:
            self.clean_sheets += 1
        self.matches += 1


def _default_home_stats() -> VenueStats:
    return VenueStats(ema_scored=1.5, ema_conceded=1.0)


def _default_away_stats() -> VenueStats:
    return VenueStats(ema_scored=1.0, ema_conceded=1.5)


@dataclass
class TeamState:
    home: VenueStats = field(default_factory=_default_home_stats)
    away: VenueStats = field(default_factory=_default_away_stats)
    points_history: list[int] = field(default_factory=list)
    goal_diff_history: list[int] = field(default_factory=list)
    season_points: int = 0

    def form(self, window: int) -> int:
        return sum(self.points_history[-window:])

    def recent_goal_diff(self, window: int) -> int:
        return sum(self.goal_diff_history[-window:])

    def reset_season(self) -> None:
        """Forma, punkty i bilans zerują się z nowym sezonem; EMA ataku/obrony przechodzi dalej."""
        self.points_history = []
        self.goal_diff_history = []
        self.season_points = 0


class LeagueState:
    def __init__(self, alpha: float = EMA_ALPHA, form_window: int = FORM_WINDOW) -> None:
        self.alpha = alpha
        self.form_window = form_window
        self.teams: dict[str, TeamState] = {}
        self.h2h: dict[tuple[str, str], list[int]] = {}
        self.season: str | None = None

    def start_season(self, season: str) -> None:
        if self.season is not None and season != self.season:
            for team in self.teams.values():
                team.reset_season()
        self.season = season

    def features_for(self, home: str, away: str) -> dict[str, float]:
        """Cechy meczu na podstawie aktualnego stanu (bez identyfikatorów drużyn)."""
        h = self.teams.get(home, TeamState())
        a = self.teams.get(away, TeamState())
        h2h_points = self.h2h.get((home, away), [])
        w = self.form_window
        return {
            "Forma_Gosp": h.form(w),
            "Forma_Gosc": a.form(w),
            "Atak_Dom": h.home.ema_scored,
            "Obrona_Dom": h.home.ema_conceded,
            "Atak_Wyjazd": a.away.ema_scored,
            "Obrona_Wyjazd": a.away.ema_conceded,
            "Czyste_Konta_Dom": h.home.clean_sheet_ratio,
            "Czyste_Konta_Wyjazd": a.away.clean_sheet_ratio,
            "Punkty_Sezon_Gosp": h.season_points,
            "Punkty_Sezon_Gosc": a.season_points,
            "Bilans_5_Gosp": h.recent_goal_diff(w),
            "Bilans_5_Gosc": a.recent_goal_diff(w),
            "H2H_Gosp": sum(h2h_points) / len(h2h_points) if h2h_points else NEUTRAL_H2H_POINTS,
        }

    def record_match(self, home: str, away: str, home_goals: int, away_goals: int) -> None:
        h = self.teams.setdefault(home, TeamState())
        a = self.teams.setdefault(away, TeamState())
        home_points, away_points = Outcome.from_score(home_goals, away_goals).points

        h.points_history.append(home_points)
        a.points_history.append(away_points)
        h.season_points += home_points
        a.season_points += away_points

        # H2H celowo nie jest zerowane między sezonami.
        self.h2h.setdefault((home, away), []).append(home_points)
        self.h2h.setdefault((away, home), []).append(away_points)

        h.goal_diff_history.append(home_goals - away_goals)
        a.goal_diff_history.append(away_goals - home_goals)

        h.home.record(scored=home_goals, conceded=away_goals, alpha=self.alpha)
        a.away.record(scored=away_goals, conceded=home_goals, alpha=self.alpha)


@dataclass(frozen=True)
class TeamEncoding:
    """Kodowanie nazw drużyn na liczby, osobno dla roli gospodarza i gościa."""

    home_ids: dict[str, int]
    away_ids: dict[str, int]

    @classmethod
    def fit(cls, matches: pd.DataFrame) -> "TeamEncoding":
        return cls(
            home_ids={name: i for i, name in enumerate(sorted(matches[HOME_TEAM].unique()))},
            away_ids={name: i for i, name in enumerate(sorted(matches[AWAY_TEAM].unique()))},
        )

    def encode(self, home: str, away: str) -> tuple[int, int]:
        if home not in self.home_ids:
            raise UnknownTeamError(f"Brak historii meczów domowych: {home}")
        if away not in self.away_ids:
            raise UnknownTeamError(f"Brak historii meczów wyjazdowych: {away}")
        return self.home_ids[home], self.away_ids[away]


def compute_state_features(matches: pd.DataFrame) -> tuple[pd.DataFrame, LeagueState]:
    """Zwraca cechy przedmeczowe dla każdego wiersza oraz stan ligi po ostatnim meczu."""
    state = LeagueState()
    rows = []
    for season, home, away, home_goals, away_goals in zip(
        matches[SEASON], matches[HOME_TEAM], matches[AWAY_TEAM],
        matches[HOME_GOALS], matches[AWAY_GOALS], strict=True,
    ):
        state.start_season(season)
        rows.append(state.features_for(home, away))
        state.record_match(home, away, int(home_goals), int(away_goals))
    return pd.DataFrame(rows, index=matches.index), state


def build_feature_matrix(
    matches: pd.DataFrame, encoding: TeamEncoding
) -> tuple[pd.DataFrame, LeagueState]:
    state_features, state = compute_state_features(matches)
    ids = pd.DataFrame(
        {
            HOME_ID: matches[HOME_TEAM].map(encoding.home_ids),
            AWAY_ID: matches[AWAY_TEAM].map(encoding.away_ids),
        },
        index=matches.index,
    )
    return pd.concat([ids, state_features], axis=1)[FEATURE_COLUMNS], state
