from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.api.deps import current_user_id
from app.database import get_db

router = APIRouter()


class FeedbackPayload(BaseModel):
    feedback: Optional[str] = None  # "up" | "down" | null to clear
    contacted: Optional[bool] = None
    notes: Optional[str] = None


@router.post("/{lead_id}/feedback")
async def submit_feedback(
    lead_id: str,
    body: FeedbackPayload,
    user_id: str = Depends(current_user_id),
):
    db = get_db()

    # Verify lead exists
    check = db.table("leads").select("id").eq("id", lead_id).execute()
    if not check.data:
        raise HTTPException(status_code=404, detail="Lead not found")

    record: dict = {"lead_id": lead_id, "user_id": user_id}
    if body.feedback is not None:
        if body.feedback not in ("up", "down"):
            raise HTTPException(status_code=422, detail="feedback must be 'up' or 'down'")
        record["feedback"] = body.feedback
    if body.contacted is not None:
        record["contacted"] = body.contacted
    if body.notes is not None:
        record["notes"] = body.notes

    db.table("lead_feedback").upsert(record, on_conflict="lead_id,user_id").execute()
    return {"ok": True}
