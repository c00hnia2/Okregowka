import threading
from collections.abc import Callable

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.schemas.admin import SettlementOut, SyncReportOut
from app.services.sync import SyncReport, run_sync

MatchesLoader = Callable[[str], pd.DataFrame]

# Ręczna synchronizacja z API i automatyczna z harmonogramu nie mogą trenować naraz.
_sync_lock = threading.Lock()


class SyncInProgressError(RuntimeError):
    pass


def run_sync_job(
    db: Session, settings: Settings, loader: MatchesLoader, force: bool = False
) -> SyncReport:
    if not _sync_lock.acquire(blocking=False):
        raise SyncInProgressError("Synchronizacja już trwa")
    try:
        matches = loader(settings.data_source)
        report = run_sync(db, matches, settings, force=force)
        db.commit()
        return report
    except Exception:
        db.rollback()
        raise
    finally:
        _sync_lock.release()


def to_report_out(report: SyncReport) -> SyncReportOut:
    r = report.results
    return SyncReportOut(
        teams_created=r.teams_created,
        matches_created=r.matches_created,
        matches_finished=r.matches_finished,
        scores_corrected=r.scores_corrected,
        settlement=SettlementOut.model_validate(report.settlement),
        retrained=report.retrained,
        model_version=report.model_version,
        predictions_created=report.predictions_created,
        ai_bets_placed=report.ai_bets_placed,
    )
