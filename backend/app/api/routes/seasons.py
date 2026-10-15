from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession
from app.schemas.standings import StandingOut
from app.services.standings import compute_standings, list_seasons

router = APIRouter(prefix="/seasons", tags=["seasons"])


@router.get("")
def get_seasons(db: DbSession) -> list[str]:
    return list_seasons(db)


@router.get("/{season:path}/standings")
def get_standings(season: str, db: DbSession) -> list[StandingOut]:
    if season not in list_seasons(db):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono sezonu")
    rows = compute_standings(db, season)
    return [StandingOut.from_row(i, row) for i, row in enumerate(rows, start=1)]
