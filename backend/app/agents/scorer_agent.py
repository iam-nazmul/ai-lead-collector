"""
Scorer Agent — claude-sonnet-4-6
Scores a lead 1–10 for a specific user based on their stack preferences,
budget requirements, and past thumbs-up/down feedback.
"""
import json
import structlog
import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.models.lead import ScoreResult
from app.models.user import UserPreferences

log = structlog.get_logger()

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_SYSTEM_PROMPT = """You are a lead-scoring assistant for a freelance software developer.
You score incoming job leads from 1 to 10 based on how well they match the developer's preferences.

Scoring rubric:
- 9-10: Perfect match — exact stack, budget in range, remote, right project type
- 7-8: Strong match — most criteria met, minor gaps
- 5-6: Partial match — some criteria met but notable mismatches
- 3-4: Weak match — significant mismatches
- 1-2: Poor match — almost nothing aligns

Respond ONLY with valid JSON:
{
  "score": 7,
  "reasoning": "one or two sentences explaining the score"
}"""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=15))
async def score_lead(
    lead_text: str,
    extracted: dict,
    prefs: UserPreferences,
    recent_thumbs: list[dict] | None = None,
) -> ScoreResult:
    """
    Scores a lead for a user.

    recent_thumbs: list of {"text": str, "feedback": "up"|"down"} from the user's
    recent feedback history — gives the scorer context on their taste.
    """
    prefs_block = _build_prefs_block(prefs, recent_thumbs or [])
    lead_block = _build_lead_block(lead_text, extracted)

    response = _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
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
                "content": f"{prefs_block}\n\n{lead_block}",
            }
        ],
    )

    raw = response.content[0].text.strip()
    try:
        data = json.loads(raw)
        score = max(1, min(10, int(data["score"])))
        return ScoreResult(score=score, reasoning=str(data.get("reasoning", "")))
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        log.warning("scorer_parse_error", error=str(e), raw=raw[:200])
        return ScoreResult(score=5, reasoning="Could not score — defaulting to 5.")


def _build_prefs_block(prefs: UserPreferences, thumbs: list[dict]) -> str:
    lines = [
        "## Developer Preferences",
        f"- Preferred stack: {', '.join(prefs.preferred_stack) or 'any'}",
        f"- Preferred types: {', '.join(prefs.preferred_types) or 'any'}",
        f"- Remote only: {prefs.remote_only}",
    ]
    if prefs.min_budget or prefs.max_budget:
        lo = f"${prefs.min_budget}" if prefs.min_budget else "any"
        hi = f"${prefs.max_budget}" if prefs.max_budget else "any"
        lines.append(f"- Budget range: {lo} – {hi}/mo")

    if thumbs:
        lines.append("\n## Recent Feedback (for taste calibration)")
        for t in thumbs[:5]:
            icon = "👍" if t["feedback"] == "up" else "👎"
            lines.append(f"{icon} {t['text'][:120]}")

    return "\n".join(lines)


def _build_lead_block(text: str, extracted: dict) -> str:
    parts = ["## Lead to Score", f"Original post:\n{text[:1500]}"]
    if extracted:
        parts.append(f"\nExtracted info:\n{json.dumps(extracted, indent=2)}")
    return "\n".join(parts)
