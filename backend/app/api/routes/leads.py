from fastapi import APIRouter, Depends, HTTPException, Query
from app.api.deps import current_user_id
from app.database import get_db

router = APIRouter()


@router.get("")
async def list_leads(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    min_score: int = Query(1, ge=1, le=10),
    lead_type: str | None = Query(None),
    remote_only: bool = Query(False),
    stack: str | None = Query(None, description="Comma-separated stack filter"),
    user_id: str = Depends(current_user_id),
):
    db = get_db()
    offset = (page - 1) * per_page

    query = (
        db.table("leads")
        .select(
            "id, hn_id, hn_url, author, description, stack, budget_text, budget_min, "
            "budget_max, remote, lead_type, timeline, contact, posted_at, extracted_at, "
            "lead_scores(score, score_reasoning), "
            "lead_feedback(feedback, contacted)"
        )
        .eq("lead_scores.user_id", user_id)
        .eq("lead_feedback.user_id", user_id)
        .gte("lead_scores.score", min_score)
        .order("lead_scores.score", desc=True)
        .range(offset, offset + per_page - 1)
    )

    if lead_type:
        query = query.eq("lead_type", lead_type)
    if remote_only:
        query = query.eq("remote", True)
    if stack:
        tags = [t.strip() for t in stack.split(",") if t.strip()]
        query = query.overlaps("stack", tags)

    result = query.execute()
    leads = result.data or []

    # Flatten nested score/feedback into the lead object
    for lead in leads:
        scores = lead.pop("lead_scores", None) or []
        feedbacks = lead.pop("lead_feedback", None) or []
        lead["score"] = scores[0]["score"] if scores else None
        lead["score_reasoning"] = scores[0].get("score_reasoning") if scores else None
        lead["feedback"] = feedbacks[0]["feedback"] if feedbacks else None
        lead["contacted"] = feedbacks[0]["contacted"] if feedbacks else False

    return {"leads": leads, "page": page, "per_page": per_page}


@router.get("/{lead_id}")
async def get_lead(lead_id: str, user_id: str = Depends(current_user_id)):
    db = get_db()
    result = (
        db.table("leads")
        .select(
            "*, "
            "lead_scores(score, score_reasoning), "
            "lead_feedback(feedback, contacted, notes)"
        )
        .eq("id", lead_id)
        .eq("lead_scores.user_id", user_id)
        .eq("lead_feedback.user_id", user_id)
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Lead not found")

    lead = result.data
    scores = lead.pop("lead_scores", None) or []
    feedbacks = lead.pop("lead_feedback", None) or []
    lead["score"] = scores[0]["score"] if scores else None
    lead["score_reasoning"] = scores[0].get("score_reasoning") if scores else None
    lead["feedback"] = feedbacks[0]["feedback"] if feedbacks else None
    lead["contacted"] = feedbacks[0].get("contacted", False) if feedbacks else False
    lead["feedback_notes"] = feedbacks[0].get("notes") if feedbacks else None

    return lead
