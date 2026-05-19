from fastapi import APIRouter, Depends
from app.api.deps import current_user_id
from app.database import get_db

router = APIRouter()


@router.get("")
async def get_stats(user_id: str = Depends(current_user_id)):
    db = get_db()

    # Total leads in DB
    total_leads = db.table("leads").select("id", count="exact").execute()

    # Leads scored for this user
    scored = (
        db.table("lead_scores")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .execute()
    )

    # High-quality leads (score >= 7)
    high_quality = (
        db.table("lead_scores")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .gte("score", 7)
        .execute()
    )

    # Thumbs up / down
    thumbs_up = (
        db.table("lead_feedback")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("feedback", "up")
        .execute()
    )
    thumbs_down = (
        db.table("lead_feedback")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("feedback", "down")
        .execute()
    )

    # Contacted
    contacted = (
        db.table("lead_feedback")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("contacted", True)
        .execute()
    )

    # Digests sent
    digests = (
        db.table("digests")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .eq("status", "sent")
        .execute()
    )

    return {
        "total_leads": total_leads.count or 0,
        "leads_scored_for_you": scored.count or 0,
        "high_quality_leads": high_quality.count or 0,
        "thumbs_up": thumbs_up.count or 0,
        "thumbs_down": thumbs_down.count or 0,
        "contacted": contacted.count or 0,
        "digests_sent": digests.count or 0,
    }
