from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.types import UTCDateTime, utcnow
from app.models.model_version import ModelVersion


class Prediction(Base):
    """Predykcja meczu przez konkretną wersję modelu.

    Po każdym treningu powstaje nowy rekord, a poprzedni traci `is_current`.
    Historia zostaje, więc zakład zawsze wskazuje kurs, przy którym go postawiono.
    """

    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_match_current", "match_id", "is_current"),
        CheckConstraint(
            "p_home >= 0 AND p_draw >= 0 AND p_away >= 0", name="probabilities_non_negative"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id"), index=True)
    p_home: Mapped[float]
    p_draw: Mapped[float]
    p_away: Mapped[float]
    home_xg: Mapped[float | None]
    away_xg: Mapped[float | None]
    is_current: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)

    model_version: Mapped[ModelVersion] = relationship()
    goal_lines: Mapped[list["GoalLinePrediction"]] = relationship(
        cascade="all, delete-orphan", order_by="GoalLinePrediction.line"
    )


class GoalLinePrediction(Base):
    """P(over) dla linii bramkowej; P(under) = 1 − P(over)."""

    __tablename__ = "goal_line_predictions"
    __table_args__ = (
        UniqueConstraint("prediction_id", "line", name="uq_goal_line_predictions_prediction_line"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id", ondelete="CASCADE"))
    line: Mapped[float]
    p_over: Mapped[float]
