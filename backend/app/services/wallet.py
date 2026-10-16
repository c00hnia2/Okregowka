from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import TransactionKind, User, WalletTransaction

SIGNUP_BONUS = 1000


class InsufficientFundsError(Exception):
    def __init__(self, balance: int, amount: int) -> None:
        super().__init__(f"Za mało punktów: saldo {balance}, potrzeba {-amount}")
        self.balance = balance
        self.amount = amount


@dataclass(frozen=True)
class TransactionRow:
    transaction: WalletTransaction
    balance_after: int


def get_balance(db: Session, user_id: int) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
            WalletTransaction.user_id == user_id
        )
    )
    return int(total)


def post_transaction(
    db: Session, user_id: int, amount: int, kind: TransactionKind, reference: str
) -> WalletTransaction:
    """Księguje zmianę salda; obciążenie, po którym saldo spadłoby poniżej zera, jest odrzucane.

    Blokada wiersza użytkownika (SELECT … FOR UPDATE) szereguje równoległe operacje
    na tym samym portfelu, więc dwa jednoczesne zakłady nie wydadzą tych samych punktów.
    Nie zatwierdza transakcji – robi to wywołujący.
    """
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
        balance -= int(db.scalar(select(func.coalesce(func.sum(newer.c.amount), 0))))

    rows = []
    for entry in entries:
        rows.append(TransactionRow(entry, balance))
        balance -= entry.amount
    return rows
