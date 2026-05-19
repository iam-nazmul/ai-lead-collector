"""
APScheduler setup — runs ingestion every hour and digests at 7 AM UTC.
"""
import asyncio
import structlog
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings

log = structlog.get_logger()
_scheduler = BackgroundScheduler()


def _run_ingestion():
    from app.ingestion.hn_fetcher import fetch_and_queue_new_posts
    from app.processing.pipeline import run_pipeline

    async def _inner():
        count = await fetch_and_queue_new_posts()
        log.info("ingestion_queued", new_posts=count)
        stats = await run_pipeline()
        log.info("pipeline_stats", **stats)

    asyncio.run(_inner())


def _run_digests():
    from app.delivery.email_sender import send_digests_to_all_users
    send_digests_to_all_users()


def start_scheduler():
    _scheduler.add_job(
        _run_ingestion,
        trigger=IntervalTrigger(minutes=settings.ingestion_interval_minutes),
        id="ingestion",
        replace_existing=True,
        misfire_grace_time=300,
    )
    _scheduler.add_job(
        _run_digests,
        trigger=CronTrigger(hour=settings.digest_cron_hour, minute=0),
        id="digests",
        replace_existing=True,
    )
    _scheduler.start()
    log.info(
        "scheduler_started",
        ingestion_interval_min=settings.ingestion_interval_minutes,
        digest_hour=settings.digest_cron_hour,
    )


def shutdown_scheduler():
    _scheduler.shutdown(wait=False)
    log.info("scheduler_stopped")
