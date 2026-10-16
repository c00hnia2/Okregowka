"""points with cents

Kwoty punktów (portfel, stawki, wygrane) mają dwa miejsca po przecinku: NUMERIC(12, 2).

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-16 14:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_COLUMNS = [
    ("wallet_transactions", "amount", False),
    ("bets", "stake", False),
    ("bets", "potential_payout", False),
    ("bets", "payout", True),
]


def upgrade() -> None:
    for table, column, nullable in _COLUMNS:
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column(
                column,
                existing_type=sa.Integer(),
                type_=sa.Numeric(12, 2),
                existing_nullable=nullable,
            )
    # Otwarte kupony miały wygraną obciętą do pełnych punktów – liczymy ją od nowa z groszami.
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "UPDATE bets SET potential_payout = trunc(stake * odds::numeric, 2) "
            "WHERE status = 'open'"
        )


def downgrade() -> None:
    # Grosze są obcinane – liczby całkowite nie pomieszczą części ułamkowej.
    for table, column, nullable in _COLUMNS:
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column(
                column,
                existing_type=sa.Numeric(12, 2),
                type_=sa.Integer(),
                existing_nullable=nullable,
                postgresql_using=f"trunc({column})::integer",
            )
