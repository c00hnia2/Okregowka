import asyncio
import logging

from app.core.config import Settings
from app.core.database import SessionLocal
from app.jobs.tasks import run_sync_job, to_report_out
from ml.data_loader import load_matches

logger = logging.getLogger(__name__)


def _sync_once(settings: Settings) -> None:
    with SessionLocal() as db:
        report = run_sync_job(db, settings, load_matches)
    logger.info("Synchronizacja zakończona: %s", to_report_out(report).model_dump())


async def sync_periodically(settings: Settings) -> None:
    interval = settings.sync_interval_minutes * 60
    while True:
        try:
            await asyncio.to_thread(_sync_once, settings)
        except Exception:
            logger.exception("Synchronizacja nie powiodła się")
        await asyncio.sleep(interval)
