"""Rozliczanie kuponów po zakończeniu meczów."""

import math
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.types import utcnow
from app.models import (
    Bet,
    BetLeg,
    BetMarket,
    BetSelection,
    BetStatus,
    Match,
    MatchStatus,
    TransactionKind,
)
from app.services.bets import payout_for
from app.services.wallet import post_transaction


@dataclass
class SettlementReport:
    legs_settled: int = 0
    bets_won: int = 0
    bets_lost: int = 0
    bets_refunded: int = 0
    paid_out: Decimal = field(default_factory=lambda: Decimal("0.00"))

    @property
    def bets_settled(self) -> int:
        return self.bets_won + self.bets_lost + self.bets_refunded


def leg_outcome(leg: BetLeg, match: Match) -> BetStatus | None:
    """Wynik zdarzenia; None, dopóki mecz się nie zakończył."""
    if match.status == MatchStatus.CANCELLED:
        return BetStatus.REFUNDED
    if match.status != MatchStatus.FINISHED or match.home_goals is None or match.away_goals is None:
        return None

    home, away = match.home_goals, match.away_goals
    if leg.market == BetMarket.MATCH_RESULT:
        actual = (
            BetSelection.HOME if home > away else BetSelection.AWAY if away > home
            else BetSelection.DRAW
        )
        won = leg.selection == actual
    else:
        total = home + away
        if math.isclose(total, leg.line):
            return BetStatus.REFUNDED
        won = (total > leg.line) == (leg.selection == BetSelection.OVER)
    return BetStatus.WON if won else BetStatus.LOST


def _settle_coupon(db: Session, bet: Bet, report: SettlementReport) -> None:
    statuses = [leg.status for leg in bet.legs]
    if BetStatus.LOST in statuses:
        # AKO przegrywa od razu – pozostałe mecze nie mogą już tego zmienić.
        bet.status, bet.payout = BetStatus.LOST, Decimal("0.00")
        report.bets_lost += 1
    elif BetStatus.OPEN in statuses:
        return
    elif all(s == BetStatus.REFUNDED for s in statuses):
        bet.status, bet.payout = BetStatus.REFUNDED, bet.stake
        post_transaction(db, bet.user_id, bet.stake, TransactionKind.BET_REFUND, f"bet:{bet.id}")
        report.bets_refunded += 1
    else:
        # Zwrócone zdarzenia liczą się po kursie 1.00.
        odds = round(math.prod(leg.odds for leg in bet.legs if leg.status == BetStatus.WON), 2)
        bet.status, bet.payout = BetStatus.WON, payout_for(bet.stake, odds)
        post_transaction(db, bet.user_id, bet.payout, TransactionKind.BET_PAYOUT, f"bet:{bet.id}")
        report.bets_won += 1
        report.paid_out += bet.payout
    bet.settled_at = utcnow()


def settle_bets(db: Session) -> SettlementReport:
    """Rozlicza zdarzenia z zakończonych (lub odwołanych) meczów i kupony, które się domknęły.

    Rozliczony kupon jest ostateczny – późniejsza korekta wyniku w arkuszu go nie zmienia.
    Nie zatwierdza transakcji – robi to wywołujący.
    """
    report = SettlementReport()
    # Także już przegrane AKO – ich pozostałe zdarzenia też dostają wynik.
    bets = db.scalars(
        select(Bet)
        .where(
            Bet.id.in_(
                select(BetLeg.bet_id)
                .join(Match, Match.id == BetLeg.match_id)
                .where(
                    BetLeg.status == BetStatus.OPEN,
                    Match.status.in_([MatchStatus.FINISHED, MatchStatus.CANCELLED]),
                )
            )
        )
        .options(selectinload(Bet.legs).selectinload(BetLeg.match))
        .order_by(Bet.id)
    ).all()

    for bet in bets:
        for leg in bet.legs:
            if leg.status == BetStatus.OPEN and (outcome := leg_outcome(leg, leg.match)):
                leg.status = outcome
                report.legs_settled += 1
        if bet.status == BetStatus.OPEN:
            _settle_coupon(db, bet, report)

    db.flush()
    return report
