from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Match, MatchStatus, Prediction


def _with_details(stmt: Select[tuple[Match]]) -> Select[tuple[Match]]:
    return stmt.options(
        joinedload(Match.home_team),
        joinedload(Match.away_team),
        selectinload(Match.current_prediction).options(
            selectinload(Prediction.goal_lines), joinedload(Prediction.model_version)
        ),
    )


def list_matches(
    db: Session,
    season: str | None = None,
    round: int | None = None,
    status: MatchStatus | None = None,
    team_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Match]:
    """Zaplanowane: od najbliższego; pozostałe: od najnowszego."""
    stmt = select(Match)
    if season is not None:
        stmt = stmt.where(Match.season == season)
    if round is not None:
        stmt = stmt.where(Match.round == round)
    if status is not None:
        stmt = stmt.where(Match.status == status)
    if team_id is not None:
        stmt = stmt.where(or_(Match.home_team_id == team_id, Match.away_team_id == team_id))

    if status == MatchStatus.SCHEDULED:
        stmt = stmt.order_by(Match.kickoff_at.asc().nulls_last(), Match.id)
    else:
        stmt = stmt.order_by(Match.sequence.desc().nulls_first(), Match.kickoff_at, Match.id)

    return list(db.scalars(_with_details(stmt).limit(limit).offset(offset)).unique())


def get_match(db: Session, match_id: int) -> Match | None:
    return db.scalars(_with_details(select(Match).where(Match.id == match_id))).unique().first()
