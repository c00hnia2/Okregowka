"""Gracz-AI: obstawia każdy mecz najbardziej prawdopodobnym wynikiem według modelu.

Kursy są „uczciwe” (1/p), więc AI nie ma przewagi nad rynkiem – jest punktem odniesienia:
gracz, który go wyprzedza w rankingu, typuje lepiej niż sam model.
"""

import secrets
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import hash_password
from app.core.types import utcnow
from app.models import (
    Bet,
    BetLeg,
    BetMarket,
    BetSelection,
    Match,
    MatchStatus,
    TransactionKind,
    User,
)
from app.services.bets import CouponRequest, LegRequest, add_coupons, betting_closed_reason
from app.services.wallet import SIGNUP_BONUS, get_balance, post_transaction
from ml.odds import fair_odds

AI_USERNAME = "AI_Okregowka"
AI_USERNAME_KEY = AI_USERNAME.casefold()
AI_EMAIL = "ai@okregowka.invalid"
AI_STAKE = Decimal("10.00")


def get_ai_player(db: Session) -> User:
    """Zwraca konto gracza-AI, zakładając je przy pierwszym użyciu."""
    user = db.scalar(select(User).where(User.username_key == AI_USERNAME_KEY))
    if user is not None:
        return user
    user = User(
        username=AI_USERNAME,
        username_key=AI_USERNAME_KEY,
        email=AI_EMAIL,
        # Losowe hasło, którego nikt nie zna; logowanie botów i tak jest zablokowane.
        password_hash=hash_password(secrets.token_urlsafe(32)),
        is_bot=True,
    )
    db.add(user)
    db.flush()
    post_transaction(db, user.id, SIGNUP_BONUS, TransactionKind.SIGNUP_BONUS, "signup")
    return user


def _favourite(match: Match) -> tuple[BetSelection, float]:
    p = match.current_prediction
    picks = [
        (BetSelection.HOME, p.p_home),
        (BetSelection.DRAW, p.p_draw),
        (BetSelection.AWAY, p.p_away),
    ]
    return max(picks, key=lambda pick: pick[1])


def place_ai_bets(db: Session) -> int:
    """Stawia zakłady AI na mecze, których jeszcze nie obstawił; zwraca ich liczbę.

    Nie zatwierdza transakcji – robi to wywołujący.
    """
    ai = get_ai_player(db)
    already_bet = (
        select(BetLeg.match_id).join(Bet, Bet.id == BetLeg.bet_id).where(Bet.user_id == ai.id)
    )
    matches = db.scalars(
        select(Match)
        .where(Match.status == MatchStatus.SCHEDULED, Match.id.not_in(already_bet))
        .options(
            joinedload(Match.home_team),
            joinedload(Match.away_team),
            joinedload(Match.current_prediction),
        )
        .order_by(Match.kickoff_at, Match.id)
    ).all()

    balance = get_balance(db, ai.id)
    placed = 0
    for match in matches:
        if betting_closed_reason(match) is not None:
            continue
        if balance < AI_STAKE:
            refill = f"ai_refill:{utcnow().isoformat()}"
            post_transaction(db, ai.id, SIGNUP_BONUS, TransactionKind.ADJUSTMENT, refill)
            balance += SIGNUP_BONUS
        selection, probability = _favourite(match)
        odds = fair_odds(probability)
        if odds is None or round(odds, 2) <= 1:
            continue
        leg = LegRequest(match.id, BetMarket.MATCH_RESULT, selection, odds)
        add_coupons(db, ai.id, [CouponRequest(stake=AI_STAKE, legs=[leg])])
        balance -= AI_STAKE
        placed += 1
    return placed
