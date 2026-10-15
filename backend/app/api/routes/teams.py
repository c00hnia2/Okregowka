from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import Team
from app.schemas.matches import TeamOut

router = APIRouter(tags=["teams"])


@router.get("/teams")
def list_teams(db: DbSession) -> list[TeamOut]:
    return [TeamOut.model_validate(t) for t in db.scalars(select(Team).order_by(Team.name))]
