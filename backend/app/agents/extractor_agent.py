"""
Extractor Agent — claude-sonnet-4-6
Pulls structured fields from a confirmed freelance opportunity post.
"""
import json
import structlog
import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.models.lead import ExtractionResult

log = structlog.get_logger()

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_SYSTEM_PROMPT = """You extract structured information from Hacker News freelance opportunity posts.

Extract the following fields (use null if not mentioned):

- stack: array of technologies/languages/frameworks mentioned (e.g. ["Python", "React", "PostgreSQL"])
- budget_min: minimum budget in USD as integer (monthly for contracts, total for projects); null if not specified
- budget_max: maximum budget in USD as integer; null if not specified
- budget_text: raw budget mention from the post (e.g. "$5k-$8k/mo", "equity + salary")
- remote: true if remote is explicitly offered, false if explicitly on-site only, null if not mentioned
- timeline: project timeline or urgency (e.g. "3 months", "ASAP", "ongoing"); null if not mentioned
- contact: email, HN username to contact, or "reply to thread"; null if not clear
- lead_type: one of "contract", "project", "full-time", "equity" — best guess
- description: 1-2 sentence plain-English summary of the opportunity

Respond ONLY with valid JSON matching these exact field names. Do not wrap in markdown."""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=15))
async def extract_lead(text: str) -> ExtractionResult:
    """Extracts structured fields from an opportunity post."""
    response = _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        system=[
            {
                "type": "text",
                "text": _SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": f"Extract from this HN post:\n\n{text[:4000]}",
            }
        ],
    )

    raw = response.content[0].text.strip()
    # Strip markdown fences if model wrapped it anyway
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        data = json.loads(raw)
        return ExtractionResult(
            stack=data.get("stack") or [],
            budget_min=_safe_int(data.get("budget_min")),
            budget_max=_safe_int(data.get("budget_max")),
            budget_text=data.get("budget_text"),
            remote=data.get("remote"),
            timeline=data.get("timeline"),
            contact=data.get("contact"),
            lead_type=data.get("lead_type"),
            description=data.get("description") or "",
        )
    except (json.JSONDecodeError, KeyError) as e:
        log.warning("extractor_parse_error", error=str(e), raw=raw[:300])
        return ExtractionResult(description="Extraction failed — review manually.")


def _safe_int(val) -> int | None:
    try:
        return int(val) if val is not None else None
    except (ValueError, TypeError):
        return None
