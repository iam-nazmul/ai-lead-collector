"""
Email Sender — wraps Resend to send daily digests and tracks delivery.
"""
import structlog
import resend
from datetime import datetime, timezone

from app.config import settings
from app.database import get_db
from app.delivery.digest_builder import build_digest_for_user

log = structlog.get_logger()

resend.api_key = settings.resend_api_key


def send_digest_to_user(user_id: str, email: str) -> bool:
    """Builds and sends the digest. Returns True on success."""
    digest = build_digest_for_user(user_id)
    if not digest:
        log.info("digest_empty", user_id=user_id)
        return False

    try:
        response = resend.Emails.send(
            {
                "from": settings.email_from,
                "to": [email],
                "subject": digest["subject"],
                "html": digest["html"],
            }
        )
        email_id = response.get("id") if isinstance(response, dict) else str(response)
        _record_digest(user_id, digest["lead_ids"], email_id, "sent")
        log.info("digest_sent", user_id=user_id, email_id=email_id, leads=len(digest["lead_ids"]))
        return True

    except Exception as e:
        log.error("digest_send_error", user_id=user_id, error=str(e))
        _record_digest(user_id, digest.get("lead_ids", []), None, "failed")
        return False


def send_digests_to_all_users():
    """Called by the scheduler at 7 AM per user timezone (simplified: runs once globally)."""
    db = get_db()
    result = (
        db.table("user_profiles")
        .select("id, email")
        .eq("digest_enabled", True)
        .execute()
    )
    users = result.data or []
    log.info("digest_run_start", user_count=len(users))

    sent = 0
    for user in users:
        try:
            if send_digest_to_user(user["id"], user["email"]):
                sent += 1
        except Exception as e:
            log.error("digest_user_error", user_id=user["id"], error=str(e))

    log.info("digest_run_done", sent=sent, total=len(users))


def _record_digest(user_id: str, lead_ids: list, email_id: str | None, status: str):
    db = get_db()
    db.table("digests").insert(
        {
            "user_id": user_id,
            "lead_ids": lead_ids,
            "email_id": email_id,
            "status": status,
            "sent_at": datetime.now(tz=timezone.utc).isoformat(),
        }
    ).execute()
