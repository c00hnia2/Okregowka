"""Statystyki graczy i ranking."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.types import to_points
from app.models import Bet, BetStatus, User


@dataclass(frozen=True)
class PlayerStats:
    user_id: int
    username: str
    is_bot: bool
    bets_open: int
    bets_won: int
    bets_lost: int
    bets_refunded: int
    # Stawki i wypłaty tylko z rozliczonych kuponów – otwarte jeszcze nic nie znaczą.
    staked: Decimal
    returned: Decimal
    biggest_win: Decimal | None
    best_odds_won: float | None

    @property
    def bets_settled(self) -> int:
        return self.bets_won + self.bets_lost + self.bets_refunded

    @property
    def profit(self) -> Decimal:
        return self.returned - self.staked

    @property
    def roi(self) -> float | None:
        """Zysk na każdy postawiony punkt (np. 0.12 = +12%)."""
        return float(self.profit / self.staked) if self.staked else None

    @property
    def hit_rate(self) -> float | None:
        decided = self.bets_won + self.bets_lost
        return self.bets_won / decided if decided else None


@dataclass(frozen=True)
class RankedPlayer:
    position: int
    stats: PlayerStats


def _count(status: BetStatus):
    return func.sum(case((Bet.status == status, 1), else_=0))


def _sum_settled(column):
    return func.sum(case((Bet.status != BetStatus.OPEN, column), else_=0))


def _points(value) -> Decimal:
    # SQLite sumuje kwoty w liczbach zmiennoprzecinkowych.
    return to_points(str(value or 0), ROUND_HALF_UP)


def _player_stats(db: Session) -> list[PlayerStats]:
    won = Bet.status == BetStatus.WON
    stmt = (
        select(
            User.id,
            User.username,
            User.is_bot,
            _count(BetStatus.OPEN),
            _count(BetStatus.WON),
            _count(BetStatus.LOST),
            _count(BetStatus.REFUNDED),
            _sum_settled(Bet.stake),
            _sum_settled(func.coalesce(Bet.payout, 0)),
            func.max(case((won, Bet.payout))),
            func.max(case((won, Bet.odds))),
        )
        .join(Bet, Bet.user_id == User.id)
        .where(User.is_active.is_(True))
        .group_by(User.id, User.username, User.is_bot)
    )
    return [
        PlayerStats(
            user_id=row[0],
            username=row[1],
            is_bot=row[2],
            bets_open=int(row[3] or 0),
            bets_won=int(row[4] or 0),
            bets_lost=int(row[5] or 0),
            bets_refunded=int(row[6] or 0),
            staked=_points(row[7]),
            returned=_points(row[8]),
            biggest_win=_points(row[9]) if row[9] is not None else None,
            best_odds_won=float(row[10]) if row[10] is not None else None,
        )
        for row in db.execute(stmt)
    ]


def _sort_key(s: PlayerStats):
    # Najpierw zysk, przy remisie wyższy zwrot ze stawek, potem więcej rozliczonych kuponów.
    return (-s.profit, -(s.roi or 0), -s.bets_settled, s.username.casefold())


def leaderboard(db: Session) -> list[RankedPlayer]:
    """Gracze, którzy postawili choć jeden kupon, od największego zysku."""
    players = sorted(_player_stats(db), key=_sort_key)
    return [RankedPlayer(position, stats) for position, stats in enumerate(players, start=1)]


def player_ranking(db: Session, user: User) -> tuple[int | None, PlayerStats]:
    """Miejsce w rankingu (None bez kuponów) i statystyki gracza."""
    for ranked in leaderboard(db):
        if ranked.stats.user_id == user.id:
            return ranked.position, ranked.stats
    zero = Decimal("0.00")
    empty = PlayerStats(user.id, user.username, user.is_bot, 0, 0, 0, 0, zero, zero, None, None)
    return None, empty
