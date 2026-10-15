from dataclasses import dataclass


def fair_odds(probability: float) -> float | None:
    """Kurs sprawiedliwy (bez marży bukmachera): 1 / p."""
    return 1 / probability if probability > 0 else None


@dataclass(frozen=True)
class Odds:
    home: float | None
    draw: float | None
    away: float | None

    @classmethod
    def from_probabilities(cls, p_home: float, p_draw: float, p_away: float) -> "Odds":
        return cls(home=fair_odds(p_home), draw=fair_odds(p_draw), away=fair_odds(p_away))
