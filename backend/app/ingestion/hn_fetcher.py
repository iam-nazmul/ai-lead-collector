"""
HN Fetcher — pulls new comments from "Who is Hiring" and "Seeking Freelancer"
monthly threads. Tracks the last-seen comment ID per thread to avoid re-fetching.
"""
import asyncio
import hashlib
import re
import html
import structlog
import httpx
from datetime import datetime, timezone

from app.database import get_db
from app.models.lead import RawPost

log = structlog.get_logger()

HN_API = "https://hacker-news.firebaseio.com/v0"
HN_WEB = "https://news.ycombinator.com/item?id="

# Algolia search for finding monthly threads
ALGOLIA_API = "https://hn.algolia.com/api/v1/search"

THREAD_QUERIES = [
    ("who_is_hiring", "Ask HN: Who is hiring?"),
    ("seeking_freelancer", "Ask HN: Freelancer? Seeking freelancer?"),
]


async def fetch_and_queue_new_posts() -> int:
    """
    Main entry point called by the scheduler.
    Finds the current month's threads, fetches new comments, stores them.
    Returns the number of new raw posts queued.
    """
    db = get_db()
    total = 0

    async with httpx.AsyncClient(timeout=30) as client:
        for thread_type, query in THREAD_QUERIES:
            try:
                thread_id = await _find_current_thread(client, query)
                if not thread_id:
                    log.warning("thread_not_found", query=query)
                    continue

                last_seen = _get_last_seen(db, thread_id)
                new_posts = await _fetch_new_comments(client, thread_id, last_seen)

                if new_posts:
                    count = _store_raw_posts(db, new_posts, thread_type)
                    _update_fetch_state(db, thread_id, thread_type, new_posts)
                    total += count
                    log.info("fetched_posts", thread_type=thread_type, count=count)
                else:
                    log.info("no_new_posts", thread_type=thread_type)

            except Exception as e:
                log.error("fetch_error", thread_type=thread_type, error=str(e))

    return total


async def _find_current_thread(client: httpx.AsyncClient, query: str) -> int | None:
    """Finds the most recent month's thread via Algolia."""
    resp = await client.get(
        ALGOLIA_API,
        params={
            "query": query,
            "tags": "ask_hn",
            "hitsPerPage": 5,
        },
    )
    resp.raise_for_status()
    hits = resp.json().get("hits", [])
    if hits:
        return int(hits[0]["objectID"])
    return None


def _get_last_seen(db, thread_id: int) -> int:
    result = (
        db.table("hn_fetch_state")
        .select("last_comment_id")
        .eq("thread_id", thread_id)
        .execute()
    )
    if result.data:
        return result.data[0]["last_comment_id"]
    return 0


async def _fetch_new_comments(
    client: httpx.AsyncClient, thread_id: int, last_seen_id: int
) -> list[dict]:
    """Fetches the thread item and retrieves all child comments newer than last_seen_id."""
    resp = await client.get(f"{HN_API}/item/{thread_id}.json")
    resp.raise_for_status()
    thread = resp.json()
    kids = thread.get("kids", [])

    new_kids = [k for k in kids if k > last_seen_id]
    if not new_kids:
        return []

    # Fetch all new comments concurrently (batched to avoid hammering the API)
    posts = []
    batch_size = 20
    for i in range(0, len(new_kids), batch_size):
        batch = new_kids[i : i + batch_size]
        results = await asyncio.gather(
            *[_fetch_item(client, kid) for kid in batch], return_exceptions=True
        )
        for r in results:
            if isinstance(r, dict) and r.get("text"):
                posts.append(r)
        await asyncio.sleep(0.2)  # gentle rate limit

    return posts


async def _fetch_item(client: httpx.AsyncClient, item_id: int) -> dict | Exception:
    try:
        resp = await client.get(f"{HN_API}/item/{item_id}.json", timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return e


def _store_raw_posts(db, posts: list[dict], thread_type: str) -> int:
    """Inserts raw posts into the DB, skipping duplicates."""
    records = []
    for post in posts:
        text = _clean_html(post.get("text", ""))
        if len(text) < 30:
            continue
        dedup_hash = hashlib.sha256(text.encode()).hexdigest()
        records.append(
            {
                "hn_id": post["id"],
                "thread_id": post.get("parent"),
                "author": post.get("by"),
                "text": text,
                "posted_at": (
                    datetime.fromtimestamp(post["time"], tz=timezone.utc).isoformat()
                    if post.get("time")
                    else None
                ),
                "status": "pending",
                "dedup_hash": dedup_hash,
            }
        )

    if not records:
        return 0

    # upsert — ignore conflicts on hn_id / dedup_hash
    result = db.table("raw_posts").upsert(records, on_conflict="hn_id").execute()
    return len(result.data or [])


def _update_fetch_state(db, thread_id: int, thread_type: str, posts: list[dict]):
    max_id = max(p["id"] for p in posts)
    db.table("hn_fetch_state").upsert(
        {
            "thread_id": thread_id,
            "thread_type": thread_type,
            "last_fetched_at": datetime.now(tz=timezone.utc).isoformat(),
            "last_comment_id": max_id,
        },
        on_conflict="thread_id",
    ).execute()


def _clean_html(raw: str) -> str:
    """Strips HTML tags and decodes entities from HN comment text."""
    text = re.sub(r"<p>", "\n\n", raw)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()
