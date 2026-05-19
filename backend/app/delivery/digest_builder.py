"""
Digest Builder — selects top-N leads per user from the last 24h and renders HTML email.
"""
from datetime import datetime, timedelta, timezone
from app.database import get_db

TOP_N = 10


def build_digest_for_user(user_id: str) -> dict | None:
    """
    Returns {"html": str, "subject": str, "lead_ids": list[str]} or None if no leads.
    """
    db = get_db()
    since = (datetime.now(tz=timezone.utc) - timedelta(hours=24)).isoformat()

    # Top N leads scored for this user in the last 24h, ordered by score desc
    result = (
        db.table("lead_scores")
        .select(
            "score, score_reasoning, "
            "leads(id, hn_url, author, description, stack, budget_text, remote, lead_type, timeline, contact, posted_at, original_text)"
        )
        .eq("user_id", user_id)
        .gte("scored_at", since)
        .order("score", desc=True)
        .limit(TOP_N)
        .execute()
    )

    rows = result.data or []
    if not rows:
        return None

    leads = []
    for row in rows:
        lead = row.get("leads") or {}
        lead["score"] = row["score"]
        lead["score_reasoning"] = row.get("score_reasoning", "")
        leads.append(lead)

    today = datetime.now(tz=timezone.utc).strftime("%B %d, %Y")
    subject = f"Your top {len(leads)} dev leads — {today}"
    html = _render_html(leads, today)
    lead_ids = [l["id"] for l in leads if l.get("id")]

    return {"html": html, "subject": subject, "lead_ids": lead_ids}


def _render_html(leads: list[dict], date_label: str) -> str:
    cards = "\n".join(_lead_card(l) for l in leads)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #f4f4f5; margin: 0; padding: 24px; color: #18181b; }}
  .container {{ max-width: 640px; margin: 0 auto; }}
  h1 {{ font-size: 22px; font-weight: 700; margin-bottom: 4px; }}
  .subtitle {{ color: #71717a; font-size: 14px; margin-bottom: 24px; }}
  .card {{ background: #fff; border-radius: 12px; padding: 20px; margin-bottom: 16px;
           border: 1px solid #e4e4e7; }}
  .card-header {{ display: flex; justify-content: space-between; align-items: flex-start;
                  margin-bottom: 10px; }}
  .score {{ background: #18181b; color: #fff; border-radius: 8px;
            padding: 4px 10px; font-size: 13px; font-weight: 600; white-space: nowrap; }}
  .score.high {{ background: #16a34a; }}
  .score.med  {{ background: #d97706; }}
  .score.low  {{ background: #dc2626; }}
  .type-badge {{ font-size: 11px; background: #f4f4f5; border-radius: 6px;
                 padding: 2px 8px; color: #52525b; margin-right: 6px; }}
  .description {{ font-size: 15px; color: #27272a; margin-bottom: 10px; }}
  .meta {{ font-size: 13px; color: #71717a; margin-bottom: 10px; }}
  .stack {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }}
  .tag {{ font-size: 12px; background: #eff6ff; color: #1d4ed8;
          border-radius: 6px; padding: 2px 8px; }}
  .reasoning {{ font-size: 12px; color: #71717a; font-style: italic;
                border-left: 3px solid #e4e4e7; padding-left: 10px; margin-bottom: 12px; }}
  .btn {{ display: inline-block; background: #18181b; color: #fff;
          padding: 8px 18px; border-radius: 8px; text-decoration: none;
          font-size: 13px; font-weight: 600; }}
  .footer {{ text-align: center; font-size: 12px; color: #a1a1aa; margin-top: 32px; }}
</style>
</head>
<body>
<div class="container">
  <h1>Your Dev Leads</h1>
  <p class="subtitle">{date_label} · {len(leads)} opportunities matched to your preferences</p>
  {cards}
  <p class="footer">
    AI Lead Collector · <a href="{{dashboard_url}}/settings" style="color:#a1a1aa;">manage preferences</a>
    · <a href="{{unsubscribe_url}}" style="color:#a1a1aa;">unsubscribe</a>
  </p>
</div>
</body>
</html>"""


def _lead_card(lead: dict) -> str:
    score = lead.get("score", 5)
    score_class = "high" if score >= 8 else ("med" if score >= 5 else "low")
    stack_tags = "".join(
        f'<span class="tag">{t}</span>' for t in (lead.get("stack") or [])[:6]
    )
    meta_parts = []
    if lead.get("budget_text"):
        meta_parts.append(f"💰 {lead['budget_text']}")
    if lead.get("remote") is True:
        meta_parts.append("🌐 Remote")
    elif lead.get("remote") is False:
        meta_parts.append("🏢 On-site")
    if lead.get("timeline"):
        meta_parts.append(f"⏱ {lead['timeline']}")
    if lead.get("author"):
        meta_parts.append(f"👤 {lead['author']}")

    lead_type = lead.get("lead_type") or "opportunity"
    hn_url = lead.get("hn_url") or "#"
    description = lead.get("description") or "No description extracted."
    reasoning = lead.get("score_reasoning") or ""

    return f"""<div class="card">
  <div class="card-header">
    <div>
      <span class="type-badge">{lead_type}</span>
    </div>
    <span class="score {score_class}">{score}/10</span>
  </div>
  <p class="description">{description}</p>
  {"<div class='stack'>" + stack_tags + "</div>" if stack_tags else ""}
  {"<p class='meta'>" + " &nbsp;·&nbsp; ".join(meta_parts) + "</p>" if meta_parts else ""}
  {"<p class='reasoning'>" + reasoning + "</p>" if reasoning else ""}
  <a class="btn" href="{hn_url}" target="_blank">View on HN →</a>
</div>"""
