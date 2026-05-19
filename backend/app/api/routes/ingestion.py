"""
Manual ingestion trigger — useful for testing without waiting for the scheduler.
"""
import asyncio
from fastapi import APIRouter, Depends, BackgroundTasks
from app.api.deps import current_user_id
from app.ingestion.hn_fetcher import fetch_and_queue_new_posts
from app.processing.pipeline import run_pipeline

router = APIRouter()


def _run_full_pipeline():
    async def _inner():
        count = await fetch_and_queue_new_posts()
        await run_pipeline()
        return count
    asyncio.run(_inner())


@router.post("/run")
async def trigger_ingestion(
    background_tasks: BackgroundTasks,
    _: str = Depends(current_user_id),
):
    """Manually trigger one ingestion + processing cycle in the background."""
    background_tasks.add_task(_run_full_pipeline)
    return {"ok": True, "message": "Ingestion started in background."}


@router.post("/process")
async def trigger_processing(
    background_tasks: BackgroundTasks,
    _: str = Depends(current_user_id),
):
    """Process any pending raw posts already in the DB."""
    async def _process():
        return await run_pipeline()
    background_tasks.add_task(lambda: asyncio.run(_process()))
    return {"ok": True, "message": "Processing started in background."}
