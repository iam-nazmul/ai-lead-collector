from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import current_user_id
from app.database import get_db
from app.models.user import UserPreferencesUpdate

router = APIRouter()


@router.get("/me")
async def get_me(user_id: str = Depends(current_user_id)):
    db = get_db()
    profile = db.table("user_profiles").select("*").eq("id", user_id).single().execute()
    prefs = (
        db.table("user_preferences").select("*").eq("user_id", user_id).single().execute()
    )
    if not profile.data:
        raise HTTPException(status_code=404, detail="User profile not found")
    return {
        **profile.data,
        "preferences": prefs.data or {},
    }


@router.put("/me/preferences")
async def update_preferences(
    body: UserPreferencesUpdate,
    user_id: str = Depends(current_user_id),
):
    db = get_db()
    update_prefs = {}
    update_profile = {}

    if body.preferred_stack is not None:
        update_prefs["preferred_stack"] = body.preferred_stack
    if body.preferred_types is not None:
        update_prefs["preferred_types"] = body.preferred_types
    if body.min_budget is not None:
        update_prefs["min_budget"] = body.min_budget
    if body.max_budget is not None:
        update_prefs["max_budget"] = body.max_budget
    if body.remote_only is not None:
        update_prefs["remote_only"] = body.remote_only
    if body.timezone is not None:
        update_profile["timezone"] = body.timezone
    if body.digest_time is not None:
        update_profile["digest_time"] = body.digest_time
    if body.digest_enabled is not None:
        update_profile["digest_enabled"] = body.digest_enabled

    if update_prefs:
        db.table("user_preferences").upsert(
            {"user_id": user_id, **update_prefs}, on_conflict="user_id"
        ).execute()
    if update_profile:
        db.table("user_profiles").update(update_profile).eq("id", user_id).execute()

    return {"ok": True}
