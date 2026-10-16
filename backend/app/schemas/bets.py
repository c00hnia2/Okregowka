from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import Bet, BetLeg, BetMarket, BetSelection, BetStatus, MatchStatus
from app.schemas.matches import TeamOut
from app.schemas.types import PointsOut
from app.services.bets import (
    MAX_COUPONS,
    MAX_LEGS,
    MAX_STAKE,
    MIN_STAKE,
    CouponRequest,
    LegRequest,
)


class LegIn(BaseModel):
    match_id: int
    market: BetMarket
    selection: BetSelection
    line: float | None = None
    odds: float = Field(gt=1, description="Kurs, który widział gracz")

    def to_request(self) -> LegRequest:
        return LegRequest(**self.model_dump())


class CouponIn(BaseModel):
    stake: Decimal = Field(ge=MIN_STAKE, le=MAX_STAKE, decimal_places=2)
    legs: list[LegIn] = Field(min_length=1, max_length=MAX_LEGS)

    def to_request(self) -> CouponRequest:
        return CouponRequest(stake=self.stake, legs=[leg.to_request() for leg in self.legs])


class PlaceBetsIn(BaseModel):
    """Kilka kuponów naraz (np. zestaw pojedynczych) – przyjmowane wszystkie albo żaden."""

    coupons: list[CouponIn] = Field(min_length=1, max_length=MAX_COUPONS)


class BetMatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    season: str
    round: int | None
    kickoff_at: datetime | None
    status: MatchStatus
    home_team: TeamOut
    away_team: TeamOut
    home_goals: int | None
    away_goals: int | None


class BetLegOut(BaseModel):
    id: int
    match: BetMatchOut
    market: BetMarket
    selection: BetSelection
    line: float | None
    odds: float
    status: BetStatus

    @classmethod
    def from_model(cls, leg: BetLeg) -> "BetLegOut":
        return cls(
            id=leg.id,
            match=BetMatchOut.model_validate(leg.match),
            market=leg.market,
            selection=leg.selection,
            line=leg.line,
            odds=leg.odds,
            status=leg.status,
        )


class BetOut(BaseModel):
    id: int
    kind: Literal["single", "acca"]
    odds: float
    stake: PointsOut
    potential_payout: PointsOut
    status: BetStatus
    payout: PointsOut | None
    placed_at: datetime
    settled_at: datetime | None
    legs: list[BetLegOut]

    @classmethod
    def from_model(cls, b: Bet) -> "BetOut":
        return cls(
            id=b.id,
            kind="single" if len(b.legs) == 1 else "acca",
            odds=b.odds,
            stake=b.stake,
            potential_payout=b.potential_payout,
            status=b.status,
            payout=b.payout,
            placed_at=b.placed_at,
            settled_at=b.settled_at,
            legs=[BetLegOut.from_model(leg) for leg in b.legs],
        )


class OddsChangeOut(BaseModel):
    match_id: int
    market: BetMarket
    selection: BetSelection
    line: float | None
    odds: float


class PlacedBetsOut(BaseModel):
    bets: list[BetOut]
    balance: PointsOut
