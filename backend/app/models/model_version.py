from datetime import datetime

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.types import UTCDateTime


class ModelVersion(Base):
    """Jeden przebieg treningu. Aktywna jest dokładnie jedna wersja."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(32), unique=True)
    model_name: Mapped[str] = mapped_column(String(50))
    trained_at: Mapped[datetime] = mapped_column(UTCDateTime())
    n_matches: Mapped[int]
    metrics: Mapped[dict[str, float]] = mapped_column(JSON)
    artifact_path: Mapped[str] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(default=False, index=True)
