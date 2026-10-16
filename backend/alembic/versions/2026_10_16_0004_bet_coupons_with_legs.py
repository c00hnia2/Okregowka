"""bet coupons with legs

Zakład staje się kuponem z listą zdarzeń (bet_legs), co pozwala na kupony AKO.
Istniejące zakłady pojedyncze są przenoszone jako kupony z jednym zdarzeniem.

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-16 14:28:03.898003

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import app.core.types


# revision identifiers, used by Alembic.
revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('bet_legs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('bet_id', sa.Integer(), nullable=False),
    sa.Column('match_id', sa.Integer(), nullable=False),
    sa.Column('prediction_id', sa.Integer(), nullable=False),
    sa.Column('market', sa.Enum('1x2', 'total_goals', name='bet_market', native_enum=False, length=16), nullable=False),
    sa.Column('selection', sa.Enum('home', 'draw', 'away', 'over', 'under', name='bet_selection', native_enum=False, length=16), nullable=False),
    sa.Column('line', sa.Double(), nullable=True),
    sa.Column('odds', sa.Double(), nullable=False),
    sa.Column('status', sa.Enum('open', 'won', 'lost', 'refunded', name='bet_leg_status', native_enum=False, length=16), nullable=False),
    sa.CheckConstraint('odds > 1', name=op.f('ck_bet_legs_odds_above_one')),
    sa.ForeignKeyConstraint(['bet_id'], ['bets.id'], name=op.f('fk_bet_legs_bet_id_bets'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['match_id'], ['matches.id'], name=op.f('fk_bet_legs_match_id_matches')),
    sa.ForeignKeyConstraint(['prediction_id'], ['predictions.id'], name=op.f('fk_bet_legs_prediction_id_predictions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_bet_legs')),
    sa.UniqueConstraint('bet_id', 'match_id', name='uq_bet_legs_bet_match')
    )
    with op.batch_alter_table('bet_legs', schema=None) as batch_op:
        batch_op.create_index('ix_bet_legs_match_status', ['match_id', 'status'], unique=False)

    op.execute(
        "INSERT INTO bet_legs (bet_id, match_id, prediction_id, market, selection, line, odds, status) "
        "SELECT id, match_id, prediction_id, market, selection, line, odds, status FROM bets"
    )

    with op.batch_alter_table('bets', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_bets_match_status'))
        batch_op.drop_constraint(batch_op.f('fk_bets_match_id_matches'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('fk_bets_prediction_id_predictions'), type_='foreignkey')
        batch_op.drop_column('selection')
        batch_op.drop_column('prediction_id')
        batch_op.drop_column('line')
        batch_op.drop_column('match_id')
        batch_op.drop_column('market')


def downgrade() -> None:
    """Downgrade schema. Kupony AKO nie mieszczą się w starym układzie i są usuwane."""
    with op.batch_alter_table('bets', schema=None) as batch_op:
        batch_op.add_column(sa.Column('market', sa.VARCHAR(length=16), nullable=True))
        batch_op.add_column(sa.Column('match_id', sa.INTEGER(), nullable=True))
        batch_op.add_column(sa.Column('line', sa.DOUBLE(), nullable=True))
        batch_op.add_column(sa.Column('prediction_id', sa.INTEGER(), nullable=True))
        batch_op.add_column(sa.Column('selection', sa.VARCHAR(length=16), nullable=True))

    op.execute("DELETE FROM bets WHERE id IN (SELECT bet_id FROM bet_legs GROUP BY bet_id HAVING COUNT(*) > 1)")
    for column in ("market", "match_id", "line", "prediction_id", "selection"):
        op.execute(
            f"UPDATE bets SET {column} = (SELECT bet_legs.{column} FROM bet_legs "
            f"WHERE bet_legs.bet_id = bets.id)"
        )

    with op.batch_alter_table('bets', schema=None) as batch_op:
        for column in ("market", "match_id", "prediction_id", "selection"):
            batch_op.alter_column(column, nullable=False)
        batch_op.create_foreign_key(batch_op.f('fk_bets_prediction_id_predictions'), 'predictions', ['prediction_id'], ['id'])
        batch_op.create_foreign_key(batch_op.f('fk_bets_match_id_matches'), 'matches', ['match_id'], ['id'])
        batch_op.create_index(batch_op.f('ix_bets_match_status'), ['match_id', 'status'], unique=False)

    with op.batch_alter_table('bet_legs', schema=None) as batch_op:
        batch_op.drop_index('ix_bet_legs_match_status')

    op.drop_table('bet_legs')
