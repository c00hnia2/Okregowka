from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.schemas.auth import TransactionOut, UserOut, WalletOut
from app.schemas.bets import BetOut
from app.schemas.stats import PlayerStatsOut
from app.services.bets import list_bets
from app.services.stats import player_ranking
from app.services.wallet import get_balance, list_transactions

router = APIRouter(prefix="/me", tags=["me"])


@router.get("")
def get_me(user: CurrentUser, db: DbSession) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        created_at=user.created_at,
        balance=get_balance(db, user.id),
    )


@router.get("/wallet")
def get_wallet(
    user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> WalletOut:
    rows = list_transactions(db, user.id, limit=limit, offset=offset)
    return WalletOut(
        balance=get_balance(db, user.id),
        transactions=[TransactionOut.from_row(r) for r in rows],
    )


@router.get("/stats")
def get_my_stats(user: CurrentUser, db: DbSession) -> PlayerStatsOut:
    return PlayerStatsOut.build(*player_ranking(db, user))


@router.get("/bets")
def get_my_bets(
    user: CurrentUser,
    db: DbSession,
    settled: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[BetOut]:
    bets = list_bets(db, user.id, settled=settled, limit=limit, offset=offset)
    return [BetOut.from_model(b) for b in bets]
