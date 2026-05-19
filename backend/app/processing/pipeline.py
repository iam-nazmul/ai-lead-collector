"""
Processing Pipeline
Reads pending raw posts from DB and runs them through:
  Filter (Haiku) → Extract (Sonnet) → Score per user (Sonnet)
"""
import asyncio
import hashlib
import structlog
from datetime import datetime, timezone

from app.database import get_db
from app.agents.filter_agent import filter_post
from app.agents.extractor_agent import extract_lead
from app.agents.scorer_agent import score_lead
from app.models.user import UserPreferences

log = structlog.get_logger()

BATCH_SIZE = 10  # posts to process per pipeline run


async def run_pipeline(batch_size: int = BATCH_SIZE) -> dict:
    """
    Pulls pending raw posts, filters, extracts, and scores them.
    Returns counts for observability.
    """
    db = get_db()
    stats = {"processed": 0, "opportunities": 0, "filtered_out": 0, "errors": 0}

    # Fetch a batch of pending posts
    result = (
        db.table("raw_posts")
        .select("*")
        .eq("status", "pending")
        .order("fetched_at")
        .limit(batch_size)
        .execute()
    )
    posts = result.data or []
    if not posts:
        log.info("pipeline_no_pending_posts")
        return stats

    log.info("pipeline_start", batch=len(posts))

    # Mark them as processing to prevent double-processing
    post_ids = [p["id"] for p in posts]
    db.table("raw_posts").update({"status": "processing"}).in_("id", post_ids).execute()

    for post in posts:
        try:
            await _process_post(db, post, stats)
        except Exception as e:
            log.error("pipeline_post_error", hn_id=post.get("hn_id"), error=str(e))
            db.table("raw_posts").update({"status": "failed", "error": str(e)}).eq(
                "id", post["id"]
            ).execute()
            stats["errors"] += 1

    log.info("pipeline_done", **stats)
    return stats


async def _process_post(db, post: dict, stats: dict):
    text = post["text"]

    # ── Step 1: Filter ──────────────────────────────────────────────────────
    filter_result = await filter_post(text)

    if not filter_result.is_opportunity or filter_result.confidence < 0.6:
        db.table("raw_posts").update({"status": "filtered_out"}).eq(
            "id", post["id"]
        ).execute()
        stats["filtered_out"] += 1
        return

    # ── Step 2: Extract ─────────────────────────────────────────────────────
    extraction = await extract_lead(text)

    hn_id = post["hn_id"]
    dedup_hash = hashlib.sha256(text.encode()).hexdigest()

    lead_record = {
        "raw_post_id": post["id"],
        "hn_id": hn_id,
        "hn_url": f"https://news.ycombinator.com/item?id={hn_id}",
        "author": post.get("author"),
        "original_text": text,
        "stack": extraction.stack,
        "budget_min": extraction.budget_min,
        "budget_max": extraction.budget_max,
        "budget_text": extraction.budget_text,
        "remote": extraction.remote,
        "timeline": extraction.timeline,
        "contact": extraction.contact,
        "lead_type": extraction.lead_type,
        "description": extraction.description,
        "is_opportunity": True,
        "filter_confidence": filter_result.confidence,
        "posted_at": post.get("posted_at"),
        "dedup_hash": dedup_hash,
    }

    lead_result = (
        db.table("leads")
        .upsert(lead_record, on_conflict="dedup_hash")
        .execute()
    )

    if not lead_result.data:
        db.table("raw_posts").update({"status": "processed"}).eq(
            "id", post["id"]
        ).execute()
        stats["processed"] += 1
        stats["opportunities"] += 1
        return

    lead_id = lead_result.data[0]["id"]

    # ── Step 3: Score per user ───────────────────────────────────────────────
    await _score_for_all_users(db, lead_id, text, extraction.__dict__)

    db.table("raw_posts").update({"status": "processed"}).eq("id", post["id"]).execute()
    stats["processed"] += 1
    stats["opportunities"] += 1


async def _score_for_all_users(
    db, lead_id: str, text: str, extracted: dict
):
    """Scores the lead for every active user with their preferences."""
    users_result = (
        db.table("user_profiles")
        .select("id")
        .eq("digest_enabled", True)
        .execute()
    )
    users = users_result.data or []
    if not users:
        return

    tasks = [
        _score_for_user(db, lead_id, text, extracted, user["id"])
        for user in users
    ]
    await asyncio.gather(*tasks, return_exceptions=True)


async def _score_for_user(db, lead_id: str, text: str, extracted: dict, user_id: str):
    # Load user prefs
    prefs_result = (
        db.table("user_preferences").select("*").eq("user_id", user_id).execute()
    )
    prefs_data = prefs_result.data[0] if prefs_result.data else {}
    prefs = UserPreferences(
        preferred_stack=prefs_data.get("preferred_stack") or [],
        preferred_types=prefs_data.get("preferred_types") or ["contract", "project"],
        min_budget=prefs_data.get("min_budget"),
        max_budget=prefs_data.get("max_budget"),
        remote_only=prefs_data.get("remote_only", True),
    )

    # Load recent feedback for context
    thumbs_result = (
        db.table("lead_feedback")
        .select("feedback, leads(original_text)")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(10)
        .execute()
    )
    recent_thumbs = [
        {
            "feedback": row["feedback"],
            "text": (row.get("leads") or {}).get("original_text", ""),
        }
        for row in (thumbs_result.data or [])
        if row.get("feedback")
    ]

    score_result = await score_lead(text, extracted, prefs, recent_thumbs)

    db.table("lead_scores").upsert(
        {
            "lead_id": lead_id,
            "user_id": user_id,
            "score": score_result.score,
            "score_reasoning": score_result.reasoning,
        },
        on_conflict="lead_id,user_id",
    ).execute()
