from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.types import Points, UTCDateTime, utcnow


class TransactionKind(StrEnum):
    SIGNUP_BONUS = "signup_bonus"
    BET_STAKE = "bet_stake"
    BET_PAYOUT = "bet_payout"
    BET_REFUND = "bet_refund"
    ADJUSTMENT = "adjustment"


class WalletTransaction(Base):
    """Wpis w księdze punktów. Wpisów się nie edytuje ani nie usuwa – saldo to ich suma.

    (user_id, kind, reference) jest unikalne, więc np. wypłata za ten sam zakład
    nie może zostać zaksięgowana dwa razy.
    """

    __tablename__ = "wallet_transactions"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", "reference", name="uq_wallet_transactions_reference"),
        CheckConstraint("amount <> 0", name="amount_non_zero"),
        Index("ix_wallet_transactions_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    amount: Mapped[Decimal] = mapped_column(Points())
    kind: Mapped[TransactionKind] = mapped_column(
        Enum(
            TransactionKind,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
            name="transaction_kind",
        )
    )
    reference: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
