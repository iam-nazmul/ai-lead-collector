# AI Lead Collector

Curated freelance dev leads from Hacker News "Who is Hiring" and "Seeking Freelancer" threads — filtered, extracted, and scored by Claude, delivered to your inbox daily.

## How it works

```
HN API → Filter (Haiku) → Extract (Sonnet) → Score per user (Sonnet) → Digest email + Dashboard
```

1. **Ingestion** (every hour) — fetches new comments from this month's HN hiring threads, skipping already-seen comment IDs.
2. **Filter Agent** (`claude-haiku-4-5`) — cheap binary classifier. Is this a freelance dev opportunity? Drops ~70% of noise.
3. **Extractor Agent** (`claude-sonnet-4-6`) — pulls structured fields: stack, budget, remote, timeline, contact, lead type.
4. **Scorer Agent** (`claude-sonnet-4-6`) — scores 1–10 fit per user using their stack preferences and past thumbs feedback as context.
5. **Digest** (7 AM daily) — top-N leads per user rendered as HTML email, sent via Resend.
6. **Dashboard** — list, filter, thumbs up/down, mark contacted. Feedback loops back into next scoring run.

## Stack

| Layer | Tech |
|---|---|
| Backend | Python 3.11 + FastAPI + APScheduler |
| AI Agents | Anthropic SDK (Haiku + Sonnet) with prompt caching |
| Database | Supabase (Postgres + Auth) |
| Email | Resend |
| Frontend | Next.js 14 (App Router) + Tailwind CSS |
| Hosting | Railway/Fly.io (backend) · Vercel (frontend) |

## Project structure

```
ai-lead-collector/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app + CORS + lifespan
│   │   ├── config.py             # Pydantic settings from env
│   │   ├── database.py           # Supabase client singleton
│   │   ├── scheduler.py          # APScheduler (ingestion + digest cron)
│   │   ├── agents/
│   │   │   ├── filter_agent.py   # Haiku — is this an opportunity?
│   │   │   ├── extractor_agent.py# Sonnet — structured field extraction
│   │   │   └── scorer_agent.py   # Sonnet — per-user 1–10 fit score
│   │   ├── ingestion/
│   │   │   └── hn_fetcher.py     # HN Firebase API + incremental fetch
│   │   ├── processing/
│   │   │   └── pipeline.py       # Filter → Extract → Score orchestration
│   │   ├── delivery/
│   │   │   ├── digest_builder.py # Top-N leads → HTML email
│   │   │   └── email_sender.py   # Resend integration
│   │   ├── models/               # Pydantic models
│   │   └── api/routes/           # FastAPI routers (leads, users, feedback, stats)
│   ├── supabase/migrations/
│   │   └── 001_initial.sql       # Full schema + RLS policies + auth trigger
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   └── src/
│       ├── app/
│       │   ├── page.tsx              # Login (magic link)
│       │   └── (app)/
│       │       ├── dashboard/        # Stats + manual ingestion trigger
│       │       ├── leads/            # Paginated lead list with filters
│       │       │   └── [id]/         # Lead detail + feedback actions
│       │       └── settings/         # Preferences + digest config
│       ├── components/
│       │   ├── layout/Sidebar.tsx
│       │   └── leads/LeadCard.tsx
│       └── lib/
│           ├── api.ts            # Authenticated API client
│           ├── supabase.ts       # Supabase browser client
│           └── types.ts          # Shared TypeScript types
├── docker-compose.yml
└── README.md
```

## Setup

### 1. Supabase

1. Create a new project at [supabase.com](https://supabase.com)
2. Run the migration: paste `backend/supabase/migrations/001_initial.sql` into the **SQL Editor**
3. Copy your **Project URL**, **anon key**, and **service role key**

### 2. Backend

```bash
cd backend
cp .env.example .env
# Fill in ANTHROPIC_API_KEY, SUPABASE_URL, SUPABASE_ANON_KEY,
# SUPABASE_SERVICE_KEY, RESEND_API_KEY

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### 3. Frontend

```bash
cd frontend
cp .env.example .env.local
# Fill in NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY

npm install
npm run dev
# App: http://localhost:3000
```

### 4. Docker (production)

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
# Fill in all values

docker compose up --build
```

## API reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/leads` | List leads (filterable by score, type, stack, remote) |
| `GET` | `/api/leads/{id}` | Lead detail |
| `POST` | `/api/leads/{id}/feedback` | Thumbs up/down + contacted flag |
| `GET` | `/api/users/me` | Current user profile + preferences |
| `PUT` | `/api/users/me/preferences` | Update stack prefs, budget, digest settings |
| `POST` | `/api/ingestion/run` | Manually trigger one ingestion cycle |
| `GET` | `/api/stats` | Dashboard stats |
| `GET` | `/health` | Health check |

All endpoints require a Supabase JWT in `Authorization: Bearer <token>`.

## Environment variables

### Backend (`backend/.env`)

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | yes | Anthropic API key |
| `SUPABASE_URL` | yes | Supabase project URL |
| `SUPABASE_ANON_KEY` | yes | Supabase anon/public key |
| `SUPABASE_SERVICE_KEY` | yes | Supabase service role key (bypasses RLS) |
| `RESEND_API_KEY` | yes | Resend API key for email |
| `EMAIL_FROM` | yes | Sender email address |
| `SECRET_KEY` | yes | App secret (use `openssl rand -hex 32`) |
| `SENTRY_DSN` | no | Sentry DSN for error tracking |
| `INGESTION_INTERVAL_MINUTES` | no | Default: `60` |
| `DIGEST_CRON_HOUR` | no | Default: `7` (7 AM UTC) |

### Frontend (`frontend/.env.local`)

| Variable | Required | Description |
|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | yes | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | yes | Supabase anon key |
| `NEXT_PUBLIC_API_URL` | no | Default: `http://localhost:8000` |

## Cost estimate

At 1,000 HN comments/day with 3 users:
- Filter (Haiku): ~700 calls/day → ~$0.05/day
- Extract (Sonnet): ~300 calls/day → ~$0.45/day
- Score (Sonnet × 3 users): ~900 calls/day → ~$1.35/day

**~$1.85/day** total. Drops significantly with prompt caching on repeated system prompts (already implemented).

## Extending

- **More sources**: add fetchers in `backend/app/ingestion/` (Reddit, Indie Hackers, etc.)
- **Per-timezone digests**: extend the scheduler to track each user's local 7 AM
- **LLM observability**: set `LANGFUSE_PUBLIC_KEY` + `LANGFUSE_SECRET_KEY` and wrap agent calls with Langfuse tracing
- **Precision tracking**: record filter/score results and run weekly precision reports against thumbs feedback