from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import AppSettings, DbSession, get_matches_loader, require_admin
from app.jobs.tasks import MatchesLoader, SyncInProgressError, run_sync_job, to_report_out
from app.schemas.admin import FixtureImportOut, SyncReportOut
from app.schemas.fixtures import FixtureFileIn
from app.services.fixtures import import_fixtures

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
def post_fixtures(data: FixtureFileIn, db: DbSession) -> FixtureImportOut:
    report = import_fixtures(db, data)
    db.commit()
    return FixtureImportOut.model_validate(report)
