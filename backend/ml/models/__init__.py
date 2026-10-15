from collections.abc import Callable

from ml.models.base import Predictor
from ml.models.baseline import FrequencyBaseline
from ml.models.dixon_coles import DixonColesModel
from ml.models.elo import EloModel
from ml.models.feature_models import LogisticFeaturesModel, RandomForestModel

ModelFactory = Callable[[], Predictor]

# Okres półtrwania wagi meczu: ~240 meczów = jeden sezon przy 16 drużynach.
# W ewaluacji (reports/model_comparison.md) warianty 'brak wygasania' i 240 są
# statystycznie nierozróżnialne; 240 wybrano, by stare sezony traciły znaczenie
# w miarę przyrostu danych.
PRODUCTION_HALF_LIFE = 240

# Modele dostępne do treningu produkcyjnego (`python -m ml train --model-type ...`).
MODEL_REGISTRY: dict[str, ModelFactory] = {
    "dixon_coles": lambda: DixonColesModel(half_life=PRODUCTION_HALF_LIFE),
    "elo": EloModel,
    "logistic_regression": LogisticFeaturesModel,
    "random_forest": RandomForestModel,
    "baseline": FrequencyBaseline,
}

# Warianty porównywane w ewaluacji (`python -m ml evaluate`).
CANDIDATE_MODELS: dict[str, ModelFactory] = {
    "baseline": FrequencyBaseline,
    "elo": EloModel,
    "logistic_regression": LogisticFeaturesModel,
    "random_forest": RandomForestModel,
    "dixon_coles_no_decay": lambda: DixonColesModel(half_life=None),
    "dixon_coles_hl240": lambda: DixonColesModel(half_life=240),
    "dixon_coles_hl120": lambda: DixonColesModel(half_life=120),
    "dixon_coles_hl60": lambda: DixonColesModel(half_life=60),
}


def make_model(name: str) -> Predictor:
    try:
        return MODEL_REGISTRY[name]()
    except KeyError:
        raise ValueError(
            f"Nieznany model '{name}'. Dostępne: {', '.join(MODEL_REGISTRY)}"
        ) from None


__all__ = [
    "CANDIDATE_MODELS",
    "MODEL_REGISTRY",
    "DixonColesModel",
    "EloModel",
    "FrequencyBaseline",
    "LogisticFeaturesModel",
    "Predictor",
    "RandomForestModel",
    "make_model",
]
