"""Walidacja krocząca (walk-forward).

Model jest trenowany na meczach 0..k-1 i przewiduje mecze k..k+step-1,
po czym okno przesuwa się o `step`. Odtwarza to realne użycie: przed każdą
kolejką model zna wyłącznie wyniki wcześniejszych meczów.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ml.data_loader import AWAY_TEAM, HOME_TEAM, RESULT, SEASON
from ml.metrics import expected_calibration_error, score_all
from ml.models import ModelFactory
from ml.models.base import Predictor
from ml.outcomes import Outcome

DEFAULT_MIN_TRAIN = 120
DEFAULT_STEP = 8  # jedna kolejka przy 16 drużynach

PROBA_COLUMNS = {Outcome.DRAW: "p_draw", Outcome.HOME_WIN: "p_home", Outcome.AWAY_WIN: "p_away"}


@dataclass
class WalkForwardResult:
    model_name: str
    # kolumny: match_index, season, home, away, actual, p_draw, p_home, p_away
    predictions: pd.DataFrame

    @property
    def proba(self) -> np.ndarray:
        return self.predictions[[PROBA_COLUMNS[o] for o in Outcome]].to_numpy()

    @property
    def actual(self) -> np.ndarray:
        return self.predictions["actual"].to_numpy()

    def scores(self) -> dict[str, float]:
        return {
            **score_all(self.proba, self.actual),
            "ece": expected_calibration_error(self.proba, self.actual),
            "n_matches": int(len(self.predictions)),
        }


def walk_forward(
    matches: pd.DataFrame,
    factory: ModelFactory,
    min_train: int = DEFAULT_MIN_TRAIN,
    step: int = DEFAULT_STEP,
) -> WalkForwardResult:
    if min_train >= len(matches):
        raise ValueError("min_train musi być mniejsze niż liczba meczów")

    frames = []
    model: Predictor | None = None
    for cutoff in range(min_train, len(matches), step):
        train = matches.iloc[:cutoff]
        test = matches.iloc[cutoff : cutoff + step]
        model = factory().fit(train)
        proba = model.predict_proba(list(zip(test[HOME_TEAM], test[AWAY_TEAM], strict=True)))

        frame = pd.DataFrame(
            {
                "match_index": test.index,
                "season": test[SEASON].to_numpy(),
                "home": test[HOME_TEAM].to_numpy(),
                "away": test[AWAY_TEAM].to_numpy(),
                "actual": test[RESULT].to_numpy(),
            }
        )
        for outcome, column in PROBA_COLUMNS.items():
            frame[column] = proba[:, outcome]
        frames.append(frame)

    assert model is not None
    return WalkForwardResult(
        model_name=model.name, predictions=pd.concat(frames, ignore_index=True)
    )


def compare_models(
    matches: pd.DataFrame,
    candidates: dict[str, ModelFactory],
    min_train: int = DEFAULT_MIN_TRAIN,
    step: int = DEFAULT_STEP,
) -> tuple[pd.DataFrame, dict[str, WalkForwardResult]]:
    """Zwraca tabelę metryk posortowaną po RPS oraz surowe predykcje każdego modelu."""
    results: dict[str, WalkForwardResult] = {}
    rows = []
    for label, factory in candidates.items():
        result = walk_forward(matches, factory, min_train=min_train, step=step)
        results[label] = result
        rows.append({"model": label, **result.scores()})

    table = pd.DataFrame(rows).sort_values("rps").reset_index(drop=True)
    return table, results
