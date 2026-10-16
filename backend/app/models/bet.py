from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.types import Points, UTCDateTime, utcnow
from app.models.match import Match


class BetMarket(StrEnum):
    MATCH_RESULT = "1x2"
    TOTAL_GOALS = "total_goals"


class BetSelection(StrEnum):
    HOME = "home"
    DRAW = "draw"
    AWAY = "away"
    OVER = "over"
    UNDER = "under"


class BetStatus(StrEnum):
    OPEN = "open"
    WON = "won"
    LOST = "lost"
    REFUNDED = "refunded"


def _enum(enum: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum,
        native_enum=False,
        length=16,
        values_callable=lambda e: [m.value for m in e],
        name=name,
    )


class Bet(Base):
    """Kupon: pojedynczy (jedno zdarzenie) albo AKO (kilka zdarzeń, kursy się mnożą).

    Kursy są zamrażane w chwili postawienia – późniejsze przeliczenia modelu ich nie zmieniają.
    """

    __tablename__ = "bets"
    __table_args__ = (
        CheckConstraint("stake > 0", name="stake_positive"),
        CheckConstraint("odds > 1", name="odds_above_one"),
        Index("ix_bets_user_placed", "user_id", "placed_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # Kurs łączny kuponu (iloczyn kursów zdarzeń).
    odds: Mapped[float]
    stake: Mapped[Decimal] = mapped_column(Points())
    potential_payout: Mapped[Decimal] = mapped_column(Points())
    status: Mapped[BetStatus] = mapped_column(
        _enum(BetStatus, "bet_status"), default=BetStatus.OPEN
    )
    payout: Mapped[Decimal | None] = mapped_column(Points())
    placed_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    settled_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    legs: Mapped[list["BetLeg"]] = relationship(
        back_populates="bet", cascade="all, delete-orphan", order_by="BetLeg.id"
    )


class BetLeg(Base):
    """Jedno zdarzenie na kuponie."""

    __tablename__ = "bet_legs"
    __table_args__ = (
        # Dwa typy z tego samego meczu na jednym AKO byłyby od siebie zależne.
        UniqueConstraint("bet_id", "match_id", name="uq_bet_legs_bet_match"),
        CheckConstraint("odds > 1", name="odds_above_one"),
        Index("ix_bet_legs_match_status", "match_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    bet_id: Mapped[int] = mapped_column(ForeignKey("bets.id", ondelete="CASCADE"))
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"))
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id"))
    market: Mapped[BetMarket] = mapped_column(_enum(BetMarket, "bet_market"))
    selection: Mapped[BetSelection] = mapped_column(_enum(BetSelection, "bet_selection"))
    # Linia bramkowa (np. 4.5) – tylko dla rynku total_goals.
    line: Mapped[float | None]
    odds: Mapped[float]
    status: Mapped[BetStatus] = mapped_column(
        _enum(BetStatus, "bet_leg_status"), default=BetStatus.OPEN
    )

    bet: Mapped[Bet] = relationship(back_populates="legs")
    match: Mapped[Match] = relationship()
