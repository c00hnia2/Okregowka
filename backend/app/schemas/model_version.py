from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    version: str
    model_name: str
    trained_at: datetime
    n_matches: int
    metrics: dict[str, float]
