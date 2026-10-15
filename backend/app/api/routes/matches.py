from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession
from app.models import MatchStatus
from app.schemas.matches import MatchOut
from app.services.matches import get_match, list_matches

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("")
def get_matches(
    db: DbSession,
    season: str | None = None,
    round: Annotated[int | None, Query(ge=1)] = None,
    status_: Annotated[MatchStatus | None, Query(alias="status")] = None,
    team_id: int | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[MatchOut]:
    matches = list_matches(db, season, round, status_, team_id, limit, offset)
    return [MatchOut.from_model(m) for m in matches]


@router.get("/{match_id}")
def get_match_detail(match_id: int, db: DbSession) -> MatchOut:
    match = get_match(db, match_id)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono meczu")
    return MatchOut.from_model(match)
