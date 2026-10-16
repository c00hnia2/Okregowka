import math
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.types import to_points, utcnow
from app.models import (
    Bet,
    BetLeg,
    BetMarket,
    BetSelection,
    BetStatus,
    Match,
    MatchStatus,
    Prediction,
    TransactionKind,
)
from app.services.matches import get_match
from app.services.wallet import post_transaction
from ml.odds import fair_odds

MIN_STAKE = Decimal(1)
MAX_STAKE = Decimal(100_000)
MAX_LEGS = 10
MAX_COUPONS = 20
MAX_TOTAL_ODDS = 1000.0

_RESULT_SELECTIONS = {BetSelection.HOME, BetSelection.DRAW, BetSelection.AWAY}
_GOALS_SELECTIONS = {BetSelection.OVER, BetSelection.UNDER}


class BetError(Exception):
    """Kupon odrzucony z powodu stanu meczu lub nieprawidłowego typu."""


@dataclass(frozen=True)
class LegRequest:
    match_id: int
    market: BetMarket
    selection: BetSelection
    odds: float
    line: float | None = None


@dataclass(frozen=True)
class CouponRequest:
    stake: Decimal
    legs: list[LegRequest]


@dataclass(frozen=True)
class OddsChange:
    leg: LegRequest
    current_odds: float


class OddsChangedError(BetError):
    def __init__(self, changes: list[OddsChange]) -> None:
        super().__init__("Kursy zmieniły się od chwili dodania do kuponu")
        self.changes = changes


def displayed_odds(probability: float) -> float | None:
    """Kurs w postaci, w jakiej widzi go gracz – z dokładnością do setnych."""
    odds = fair_odds(probability)
    return round(odds, 2) if odds is not None else None


def payout_for(stake: Decimal, odds: float) -> Decimal:
    """Wygrana = stawka × kurs, obcięta w dół do pełnego grosza."""
    return to_points(stake * Decimal(str(odds)))


def selection_probability(
    prediction: Prediction, market: BetMarket, selection: BetSelection, line: float | None
) -> float:
    if market == BetMarket.MATCH_RESULT:
        if selection not in _RESULT_SELECTIONS or line is not None:
            raise BetError("Nieprawidłowy typ dla rynku 1X2")
        return {
            BetSelection.HOME: prediction.p_home,
            BetSelection.DRAW: prediction.p_draw,
            BetSelection.AWAY: prediction.p_away,
        }[selection]

    if selection not in _GOALS_SELECTIONS or line is None:
        raise BetError("Rynek bramkowy wymaga linii i typu over/under")
    goal_line = next((gl for gl in prediction.goal_lines if math.isclose(gl.line, line)), None)
    if goal_line is None:
        raise BetError(f"Linia {line} nie jest dostępna dla tego meczu")
    return goal_line.p_over if selection == BetSelection.OVER else 1 - goal_line.p_over


def betting_closed_reason(match: Match) -> str | None:
    if match.status != MatchStatus.SCHEDULED:
        return "zakłady na ten mecz są zamknięte"
    if match.kickoff_at is not None and match.kickoff_at <= utcnow():
        return "mecz już się rozpoczął"
    if match.current_prediction is None:
        return "model nie wyliczył jeszcze kursów"
    return None


def _match_label(match: Match) -> str:
    return f"{match.home_team.name} – {match.away_team.name}"


class _CouponBuilder:
    """Waliduje kupony, korzystając z jednego odczytu każdego meczu."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.matches: dict[int, Match] = {}
        self.changes: list[OddsChange] = []

    def _match(self, match_id: int) -> Match:
        if match_id not in self.matches:
            match = get_match(self.db, match_id)
            if match is None:
                raise LookupError("Nie znaleziono meczu")
            self.matches[match_id] = match
        return self.matches[match_id]

    def leg(self, req: LegRequest) -> BetLeg:
        match = self._match(req.match_id)
        if reason := betting_closed_reason(match):
            raise BetError(f"{_match_label(match)}: {reason}")

        prediction = match.current_prediction
        probability = selection_probability(prediction, req.market, req.selection, req.line)
        current, odds = fair_odds(probability), displayed_odds(probability)
        if current is None or odds is None or odds <= 1:
            raise BetError(f"{_match_label(match)}: ten typ nie jest dostępny")
        # Porównanie z kursem przed zaokrągleniem – JS i Python inaczej zaokrąglają „połówki”.
        if not math.isclose(current, req.odds, abs_tol=0.005):
            self.changes.append(OddsChange(req, odds))

        return BetLeg(
            match_id=match.id,
            prediction_id=prediction.id,
            market=req.market,
            selection=req.selection,
            line=req.line,
            odds=odds,
        )

    def coupon(self, user_id: int, req: CouponRequest) -> Bet:
        stake = Decimal(req.stake)
        if not MIN_STAKE <= stake <= MAX_STAKE:
            raise BetError(f"Stawka musi wynosić od {MIN_STAKE} do {MAX_STAKE} pkt")
        if stake != to_points(stake):
            raise BetError("Stawka może mieć najwyżej dwa miejsca po przecinku")
        if not 1 <= len(req.legs) <= MAX_LEGS:
            raise BetError(f"Kupon może mieć od 1 do {MAX_LEGS} zdarzeń")
        if len({leg.match_id for leg in req.legs}) != len(req.legs):
            raise BetError("Na jednym kuponie AKO może być tylko jeden typ z danego meczu")

        legs = [self.leg(leg) for leg in req.legs]
        total_odds = round(math.prod(leg.odds for leg in legs), 2)
        if total_odds > MAX_TOTAL_ODDS:
            raise BetError(f"Kurs łączny nie może przekraczać {MAX_TOTAL_ODDS:.0f}")
        return Bet(
            user_id=user_id,
            odds=total_odds,
            stake=stake,
            potential_payout=payout_for(stake, total_odds),
            status=BetStatus.OPEN,
            legs=legs,
        )


def add_coupons(db: Session, user_id: int, coupons: list[CouponRequest]) -> list[Bet]:
    """Waliduje kupony, zapisuje je i pobiera stawki; nie zatwierdza transakcji.

    Gracz przesyła kursy, które widział; jeśli model w międzyczasie któryś przeliczył,
    całość jest odrzucana, żeby nikt nie postawił „w ciemno” po innym kursie.
    """
    if not 1 <= len(coupons) <= MAX_COUPONS:
        raise BetError(f"Naraz można postawić od 1 do {MAX_COUPONS} kuponów")

    builder = _CouponBuilder(db)
    bets = [builder.coupon(user_id, coupon) for coupon in coupons]
    if builder.changes:
        raise OddsChangedError(builder.changes)

    for bet in bets:
        db.add(bet)
        db.flush()
        post_transaction(db, user_id, -bet.stake, TransactionKind.BET_STAKE, f"bet:{bet.id}")
    return bets


def place_coupons(db: Session, user_id: int, coupons: list[CouponRequest]) -> list[Bet]:
    """Przyjmuje kupony gracza – wszystkie albo żaden."""
    try:
        bets = add_coupons(db, user_id, coupons)
    except Exception:
        db.rollback()
        raise
    db.commit()
    return bets


def list_bets(
    db: Session,
    user_id: int,
    *,
    settled: bool | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Bet]:
    stmt = (
        select(Bet)
        .where(Bet.user_id == user_id)
        .options(
            selectinload(Bet.legs)
            .joinedload(BetLeg.match)
            .options(joinedload(Match.home_team), joinedload(Match.away_team))
        )
        .order_by(Bet.placed_at.desc(), Bet.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if settled is True:
        stmt = stmt.where(Bet.status != BetStatus.OPEN)
    elif settled is False:
        stmt = stmt.where(Bet.status == BetStatus.OPEN)
    return list(db.scalars(stmt))
