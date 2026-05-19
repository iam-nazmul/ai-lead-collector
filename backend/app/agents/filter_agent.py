"""
Filter Agent — claude-haiku-4-5
Fast binary classifier: is this HN comment a freelance dev opportunity?
Drops ~70% of noise cheaply before hitting the more expensive Sonnet.
"""
import json
import structlog
import anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.models.lead import FilterResult

log = structlog.get_logger()

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_SYSTEM_PROMPT = """You are a classifier that decides whether a Hacker News comment represents a genuine freelance or contract software development opportunity for a developer.

Answer YES if the comment is:
- A company or individual seeking to hire a freelance/contract developer
- A project looking for a dev collaborator (paid)
- A startup hiring contract engineers

Answer NO if the comment is:
- A developer looking for work (wrong direction)
- A job listing for a full-time salaried position (not freelance/contract)
- A discussion, question, or off-topic post
- Spam or gibberish
- A non-dev role (designer, PM, marketer) — unless it also includes dev work

Respond ONLY with valid JSON in this exact shape:
{
  "is_opportunity": true,
  "confidence": 0.95,
  "reason": "one sentence"
}"""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
async def filter_post(text: str) -> FilterResult:
    """Returns whether the post is a freelance dev opportunity."""
    response = _client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=150,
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
                "content": f"Classify this HN comment:\n\n{text[:2000]}",
            }
        ],
    )

    raw = response.content[0].text.strip()
    try:
        data = json.loads(raw)
        return FilterResult(
            is_opportunity=bool(data["is_opportunity"]),
            confidence=float(data.get("confidence", 0.5)),
            reason=str(data.get("reason", "")),
        )
    except (json.JSONDecodeError, KeyError) as e:
        log.warning("filter_parse_error", error=str(e), raw=raw[:200])
        return FilterResult(is_opportunity=False, confidence=0.0, reason="parse error")
