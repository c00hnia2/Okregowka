from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import AppSettings, DbSession, get_matches_loader, require_admin
from app.jobs.tasks import MatchesLoader, SyncInProgressError, run_sync_job, to_report_out
from app.models import Match, MatchStatus
from app.schemas.admin import FixtureImportOut, SettlementOut, SyncReportOut
from app.schemas.fixtures import FixtureFileIn
from app.services.fixtures import import_fixtures
from app.services.settlement import settle_bets

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.post("/sync")
def sync(
    db: DbSession,
    settings: AppSettings,
    loader: Annotated[MatchesLoader, Depends(get_matches_loader)],
    force: bool = False,
) -> SyncReportOut:
    try:
        report = run_sync_job(db, settings, loader, force=force)
    except SyncInProgressError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e)) from None
    return to_report_out(report)


@router.post("/fixtures")
def post_fixtures(data: FixtureFileIn, db: DbSession, settings: AppSettings) -> FixtureImportOut:
    report = import_fixtures(db, data, ai_player_enabled=settings.ai_player_enabled)
    db.commit()
    return FixtureImportOut.model_validate(report)


@router.post("/matches/{match_id}/cancel")
def cancel_match(match_id: int, db: DbSession) -> SettlementOut:
    """Odwołuje zaplanowany mecz; zdarzenia na nim są zwracane (kurs 1.00)."""
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono meczu")
    if match.status == MatchStatus.FINISHED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Mecz został już rozegrany")
    match.status = MatchStatus.CANCELLED
    db.flush()
    report = settle_bets(db)
    db.commit()
    return SettlementOut.model_validate(report)
