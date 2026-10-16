from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import User
from app.schemas.bets import BetOut
from app.schemas.stats import PlayerProfileOut, PlayerStatsOut
from app.services.bets import list_bets
from app.services.stats import leaderboard, player_ranking
from app.services.users import username_key

router = APIRouter(tags=["players"])


@router.get("/leaderboard")
def get_leaderboard(
    db: DbSession, limit: Annotated[int, Query(ge=1, le=500)] = 100
) -> list[PlayerStatsOut]:
    return [PlayerStatsOut.build(r.position, r.stats) for r in leaderboard(db)[:limit]]


@router.get("/players/{username}")
def get_player(username: str, db: DbSession) -> PlayerProfileOut:
    """Publiczny profil: statystyki i ostatnie rozliczone kupony (otwarte pozostają prywatne)."""
    user = db.scalar(
        select(User).where(User.username_key == username_key(username), User.is_active.is_(True))
    )
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono gracza")
    position, stats = player_ranking(db, user)
    # Typy AI są publiczne (w tym otwarte) – to punkt odniesienia w rankingu.
    recent = list_bets(db, user.id, settled=None if user.is_bot else True, limit=20)
    return PlayerProfileOut(
        stats=PlayerStatsOut.build(position, stats),
        member_since=user.created_at,
        recent_bets=[BetOut.from_model(b) for b in recent],
    )
