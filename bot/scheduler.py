import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import EXPIRY_INTERVAL_SECONDS
from db.client import get_client
from db import lifts as lifts_db

logger = logging.getLogger(__name__)


async def _expire_lifts() -> None:
    db = get_client()
    count = await lifts_db.expire_old_lifts(db)
    if count:
        logger.info("Scheduler: expired %d lift(s)", count)


def build_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        _expire_lifts,
        trigger="interval",
        seconds=EXPIRY_INTERVAL_SECONDS,
        id="expire_lifts",
        replace_existing=True,
    )
    return scheduler
