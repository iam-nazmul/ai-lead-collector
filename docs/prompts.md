# AI Lead Collector — Prompts Export

This file contains the original architecture spec and all three Claude agent system prompts.
Use it for prompt tuning, sharing, or Langfuse evaluation setup.

---

## Part 1 — Architecture Spec (v1)

**AI Lead Collector**
Web/app developers · Source: Hacker News · Delivery: Email + Dashboard

### System Layers

**1. Ingestion Layer** · runs hourly

| Component | Tech | Description |
|---|---|---|
| HN Fetcher | Python · Firebase API | Pulls "Who is hiring" + "Seeking freelancer" threads. New comments only (tracks last-seen IDs). |
| Raw Queue | Redis / SQS | Buffers raw posts for processing. Lets you retry without re-fetching. |

**2. AI Processing Layer** · the brain

| Component | Tech | Description |
|---|---|---|
| Filter Agent | Claude Haiku · cheap, fast | Is this a freelance dev opportunity? Yes/No + confidence. Drops 60–80% here. |
| Extractor Agent | Claude Sonnet | Pulls structured fields: stack, budget, remote, timeline, contact, type (contract/project). |
| Scorer Agent | Claude Sonnet + user prefs | Scores 1–10 fit per user. Uses their stack prefs + past thumbs feedback as context. |

**3. Data Layer**

| Component | Tech | Description |
|---|---|---|
| Leads DB | Postgres (Supabase) | Structured leads, scores, user feedback, dedup hashes. |
| Users & Prefs | Postgres + Supabase Auth | Accounts, stack preferences, digest settings, feedback history. |
| Eval Store | Postgres table | Golden set + thumbs feedback. Used to measure precision over time. |

**4. Delivery Layer**

| Component | Tech | Description |
|---|---|---|
| Digest Builder | Cron · 7 AM user TZ | Picks top N leads per user from last 24h, builds HTML email. |
| Email Sender | Resend / Postmark | Sends digest, tracks opens & clicks per lead. |
| Web Dashboard | Next.js + Tailwind | List, filter, lead detail, thumbs up/down, mark contacted. |

**5. Observability & Ops**

| Component | Tech | Description |
|---|---|---|
| Metrics | PostHog / simple SQL | Leads/day, precision, open rate, $/lead, churn. |
| LLM Logs | Langfuse / Helicone | Prompts, tokens, latency, cost. Critical for tuning. |
| Error Tracking | Sentry | Failed scrapes, LLM errors, email bounces. |

### End-to-End Data Flow

```
HN API → Raw Queue → Filter → Extract → Leads DB → Score (per user) → Digest → 📧 + 🖥
```

Feedback loop: user thumbs ↑/↓ on dashboard → Eval Store → improves Scorer's context next run.

### Recommended Stack

| Layer | Choice |
|---|---|
| Backend | Python 3.11 + FastAPI — clean async, great LLM ecosystem |
| Agents | Anthropic SDK + simple orchestration (skip heavy frameworks for v1) |
| Database | Supabase — Postgres + auth + storage in one |
| Queue / Scheduler | Redis + APScheduler, or just Supabase cron for v1 |
| Frontend | Next.js 14 + Tailwind + shadcn/ui — fast to build, looks decent |
| Email | Resend — best DX for transactional + React Email templates |
| Hosting | Railway or Fly.io for backend · Vercel for frontend |
| LLM Observability | Langfuse (self-host free) or Helicone |
| Errors | Sentry free tier |

---

## Part 2 — Agent System Prompts

### Agent 1 — Filter Agent

**Model:** `claude-haiku-4-5-20251001`
**Purpose:** Binary classifier — is this HN comment a freelance dev opportunity?
**File:** `backend/app/agents/filter_agent.py`
**Prompt caching:** Yes (system prompt cached as `ephemeral`)
**Max tokens:** 150
**Output format:** JSON

```
You are a classifier that decides whether a Hacker News comment represents a genuine
freelance or contract software development opportunity for a developer.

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
}
```

**User turn template:**
```
Classify this HN comment:

{text[:2000]}
```

**Confidence threshold:** Drop the post if `confidence < 0.6` (tunable in `pipeline.py`).

---

### Agent 2 — Extractor Agent

**Model:** `claude-sonnet-4-6`
**Purpose:** Structured field extraction from confirmed opportunities
**File:** `backend/app/agents/extractor_agent.py`
**Prompt caching:** Yes (system prompt cached as `ephemeral`)
**Max tokens:** 600
**Output format:** JSON

```
You extract structured information from Hacker News freelance opportunity posts.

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

Respond ONLY with valid JSON matching these exact field names. Do not wrap in markdown.
```

**User turn template:**
```
Extract from this HN post:

{text[:4000]}
```

---

### Agent 3 — Scorer Agent

**Model:** `claude-sonnet-4-6`
**Purpose:** Per-user 1–10 fit score using preferences + thumbs feedback history
**File:** `backend/app/agents/scorer_agent.py`
**Prompt caching:** Yes (system prompt cached as `ephemeral`)
**Max tokens:** 200
**Output format:** JSON

```
You are a lead-scoring assistant for a freelance software developer.
You score incoming job leads from 1 to 10 based on how well they match
the developer's preferences.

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
}
```

**User turn template:**
```
## Developer Preferences
- Preferred stack: {preferred_stack or "any"}
- Preferred types: {preferred_types}
- Remote only: {remote_only}
- Budget range: ${min_budget} – ${max_budget}/mo  ← omitted if not set

## Recent Feedback (for taste calibration)  ← omitted if no history
👍 {up-voted lead text[:120]}
👎 {down-voted lead text[:120]}
...up to 5 examples...

## Lead to Score
Original post:
{text[:1500]}

Extracted info:
{json.dumps(extracted_fields, indent=2)}
```

---

## Part 3 — Prompt Tuning Notes

### Filter Agent
- The `confidence < 0.6` threshold in `pipeline.py` is the main lever for precision vs. recall. Lower it to surface more leads; raise it to cut noise further.
- Common false positives: "seeking co-founder" posts, non-paying collaborations. Add them to the NO examples above if you see a pattern.
- Currently truncates input to 2,000 chars. Long multi-role posts may lose context — increase if misclassifications appear.

### Extractor Agent
- `stack` is the most useful field for scoring — if extraction misses obvious tech, add few-shot examples.
- `budget_text` intentionally preserves the raw string (e.g. "competitive equity") for display; `budget_min`/`budget_max` are the normalized integers used for filtering.
- If the model wraps output in markdown fences, the parser strips them — but it's better to reinforce "Do not wrap in markdown" in the prompt.

### Scorer Agent
- The feedback history (up to 5 recent thumbs) is the feedback loop. More thumbs = more personalized scores. Encourage users to rate leads in the first week.
- Consider adding a **negative example** few-shot pair to the system prompt if scores cluster around 5–6 instead of spreading across the range.
- The `preferred_stack` list is the strongest signal. If a user hasn't set preferences yet, scores will be generic — prompt them on first login.
