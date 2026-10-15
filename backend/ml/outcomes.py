from enum import IntEnum


class Outcome(IntEnum):
    """Wynik meczu w notacji 1X2. Wartości są etykietami klas modelu."""

    DRAW = 0
    HOME_WIN = 1
    AWAY_WIN = 2

    @classmethod
    def from_score(cls, home_goals: int, away_goals: int) -> "Outcome":
        if home_goals > away_goals:
            return cls.HOME_WIN
        if home_goals == away_goals:
            return cls.DRAW
        return cls.AWAY_WIN

    @property
    def points(self) -> tuple[int, int]:
        """Punkty ligowe (gospodarz, gość)."""
        return {
            Outcome.HOME_WIN: (3, 0),
            Outcome.DRAW: (1, 1),
            Outcome.AWAY_WIN: (0, 3),
        }[self]
