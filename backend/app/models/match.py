from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.types import UTCDateTime, utcnow
from app.models.team import Team

if TYPE_CHECKING:
    from app.models.prediction import Prediction


class MatchStatus(StrEnum):
    SCHEDULED = "scheduled"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        # W lidze każda para gospodarz–gość gra ze sobą raz w sezonie.
        UniqueConstraint("season", "home_team_id", "away_team_id", name="uq_matches_season_pair"),
        CheckConstraint("home_team_id <> away_team_id", name="distinct_teams"),
        Index("ix_matches_season_round", "season", "round"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    season: Mapped[str] = mapped_column(String(9))
    round: Mapped[int | None]
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), index=True)
    kickoff_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    status: Mapped[MatchStatus] = mapped_column(
        Enum(
            MatchStatus,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
            name="match_status",
        ),
        default=MatchStatus.SCHEDULED,
        index=True,
    )
    home_goals: Mapped[int | None]
    away_goals: Mapped[int | None]
    # Pozycja meczu w arkuszu wyników, czyli jego miejsce w chronologii ligi.
    sequence: Mapped[int | None] = mapped_column(index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)

    home_team: Mapped[Team] = relationship(foreign_keys=[home_team_id])
    away_team: Mapped[Team] = relationship(foreign_keys=[away_team_id])
    current_prediction: Mapped["Prediction | None"] = relationship(
        primaryjoin="and_(Prediction.match_id == Match.id, Prediction.is_current.is_(True))",
        viewonly=True,
        uselist=False,
    )
