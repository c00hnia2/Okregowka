from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.types import to_points
from app.models import TransactionKind, User, WalletTransaction

SIGNUP_BONUS = Decimal("1000.00")


class InsufficientFundsError(Exception):
    def __init__(self, balance: Decimal, amount: Decimal) -> None:
        super().__init__(f"Za mało punktów: saldo {balance}, potrzeba {-amount}")
        self.balance = balance
        self.amount = amount


@dataclass(frozen=True)
class TransactionRow:
    transaction: WalletTransaction
    balance_after: Decimal


def _sum_points(value) -> Decimal:
    # SQLite sumuje w liczbach zmiennoprzecinkowych (np. 899.0899999…).
    return to_points(str(value or 0), ROUND_HALF_UP)


def get_balance(db: Session, user_id: int) -> Decimal:
    return _sum_points(
        db.scalar(
            select(func.sum(WalletTransaction.amount)).where(WalletTransaction.user_id == user_id)
        )
    )


def post_transaction(
    db: Session, user_id: int, amount: Decimal, kind: TransactionKind, reference: str
) -> WalletTransaction:
    """Księguje zmianę salda; obciążenie, po którym saldo spadłoby poniżej zera, jest odrzucane.

    Blokada wiersza użytkownika (SELECT … FOR UPDATE) szereguje równoległe operacje
    na tym samym portfelu, więc dwa jednoczesne zakłady nie wydadzą tych samych punktów.
    Nie zatwierdza transakcji – robi to wywołujący.
    """
    amount = Decimal(amount)
    if amount != to_points(amount):
        raise ValueError("Kwota może mieć najwyżej dwa miejsca po przecinku")
    if amount == 0:
        raise ValueError("Kwota transakcji nie może być zerowa")
    db.execute(select(User.id).where(User.id == user_id).with_for_update())
    if amount < 0:
        balance = get_balance(db, user_id)
        if balance + amount < 0:
            raise InsufficientFundsError(balance, amount)
    entry = WalletTransaction(user_id=user_id, amount=amount, kind=kind, reference=reference)
    db.add(entry)
    db.flush()
    return entry


def list_transactions(
    db: Session, user_id: int, *, limit: int = 50, offset: int = 0
) -> list[TransactionRow]:
    """Historia od najnowszych, z saldem po każdej operacji."""
    order = (WalletTransaction.created_at.desc(), WalletTransaction.id.desc())
    entries = db.scalars(
        select(WalletTransaction)
        .where(WalletTransaction.user_id == user_id)
        .order_by(*order)
        .limit(limit)
        .offset(offset)
    ).all()
    balance = get_balance(db, user_id)
    if offset:
        newer = (
            select(WalletTransaction.amount)
            .where(WalletTransaction.user_id == user_id)
            .order_by(*order)
            .limit(offset)
            .subquery()
        )
        balance -= _sum_points(db.scalar(select(func.sum(newer.c.amount))))

    rows = []
    for entry in entries:
        rows.append(TransactionRow(entry, balance))
        balance -= entry.amount
    return rows
