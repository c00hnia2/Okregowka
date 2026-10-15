from datetime import UTC, datetime

import pandas as pd

from ml.artifact import ModelArtifact
from ml.config import DEFAULT_MODEL_NAME
from ml.data_loader import AWAY_TEAM, HOME_TEAM, RESULT
from ml.metrics import score_all
from ml.models import make_model

HOLDOUT_FRACTION = 0.2


def train_model(matches: pd.DataFrame, model_name: str = DEFAULT_MODEL_NAME) -> ModelArtifact:
    """Ocenia model na ostatnich `HOLDOUT_FRACTION` meczów, po czym trenuje go na całości.

    Metryki pochodzą z części testowej; model zapisany w artefakcie zna wszystkie mecze,
    więc do predykcji nadchodzącej kolejki używa najświeższych danych.
    """
    n_test = int(len(matches) * HOLDOUT_FRACTION)
    metrics: dict[str, float] = {"n_train": len(matches) - n_test, "n_test": n_test}

    if n_test > 0:
        train, test = matches.iloc[:-n_test], matches.iloc[-n_test:]
        holdout_model = make_model(model_name).fit(train)
        proba = holdout_model.predict_proba(
            list(zip(test[HOME_TEAM], test[AWAY_TEAM], strict=True))
        )
        metrics.update(score_all(proba, test[RESULT].to_numpy()))

    predictor = make_model(model_name).fit(matches)
    return ModelArtifact(
        predictor=predictor,
        model_name=model_name,
        metrics=metrics,
        trained_at=datetime.now(UTC),
        n_matches=len(matches),
    )
