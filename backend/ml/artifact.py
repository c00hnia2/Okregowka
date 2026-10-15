from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import joblib

from ml.models.base import Predictor


@dataclass
class ModelArtifact:
    """Wytrenowany model gotowy do predykcji, wraz z metrykami z oceny.

    Plik ładować wyłącznie z zaufanego źródła (joblib używa pickle).
    """

    predictor: Predictor
    model_name: str
    metrics: dict[str, float]
    trained_at: datetime
    n_matches: int

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)
        return path

    @staticmethod
    def load(path: Path) -> "ModelArtifact":
        artifact = joblib.load(path)
        if not isinstance(artifact, ModelArtifact):
            raise TypeError(f"{path} nie zawiera obiektu ModelArtifact")
        return artifact
