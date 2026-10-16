from datetime import datetime

from pydantic import BaseModel

from app.schemas.bets import BetOut
from app.schemas.types import PointsOut
from app.services.stats import PlayerStats


class PlayerStatsOut(BaseModel):
    position: int | None
    username: str
    is_bot: bool
    bets_open: int
    bets_settled: int
    bets_won: int
    bets_lost: int
    bets_refunded: int
    staked: PointsOut
    returned: PointsOut
    profit: PointsOut
    roi: float | None
    hit_rate: float | None
    biggest_win: PointsOut | None
    best_odds_won: float | None

    @classmethod
    def build(cls, position: int | None, s: PlayerStats) -> "PlayerStatsOut":
        return cls(
            position=position,
            username=s.username,
            is_bot=s.is_bot,
            bets_open=s.bets_open,
            bets_settled=s.bets_settled,
            bets_won=s.bets_won,
            bets_lost=s.bets_lost,
            bets_refunded=s.bets_refunded,
            staked=s.staked,
            returned=s.returned,
            profit=s.profit,
            roi=s.roi,
            hit_rate=s.hit_rate,
            biggest_win=s.biggest_win,
            best_odds_won=s.best_odds_won,
        )


class PlayerProfileOut(BaseModel):
    stats: PlayerStatsOut
    member_since: datetime
    recent_bets: list[BetOut]
