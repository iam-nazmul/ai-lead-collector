-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─── User Profiles ────────────────────────────────────────────────────────────
CREATE TABLE user_profiles (
    id          UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email       TEXT NOT NULL,
    timezone    TEXT NOT NULL DEFAULT 'UTC',
    digest_time TEXT NOT NULL DEFAULT '07:00',
    digest_enabled BOOLEAN NOT NULL DEFAULT true,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "users can read own profile"
    ON user_profiles FOR SELECT USING (auth.uid() = id);
CREATE POLICY "users can update own profile"
    ON user_profiles FOR UPDATE USING (auth.uid() = id);

-- ─── User Preferences ─────────────────────────────────────────────────────────
CREATE TABLE user_preferences (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    preferred_stack TEXT[] NOT NULL DEFAULT '{}',
    preferred_types TEXT[] NOT NULL DEFAULT ARRAY['contract', 'project'],
    min_budget      INTEGER,
    max_budget      INTEGER,
    remote_only     BOOLEAN NOT NULL DEFAULT true,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id)
);

ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;
CREATE POLICY "users can manage own prefs"
    ON user_preferences FOR ALL USING (auth.uid() = user_id);

-- ─── HN Fetch State ───────────────────────────────────────────────────────────
-- Tracks which HN threads we're watching and the last comment ID seen.
CREATE TABLE hn_fetch_state (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id       INTEGER NOT NULL UNIQUE,
    thread_type     TEXT NOT NULL,  -- 'who_is_hiring' | 'seeking_freelancer'
    month_label     TEXT,           -- e.g. "May 2025"
    last_fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_comment_id INTEGER NOT NULL DEFAULT 0
);

-- ─── Raw Posts Queue ──────────────────────────────────────────────────────────
CREATE TABLE raw_posts (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hn_id       INTEGER NOT NULL UNIQUE,
    thread_id   INTEGER NOT NULL,
    author      TEXT,
    text        TEXT NOT NULL,
    posted_at   TIMESTAMPTZ,
    fetched_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status      TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'processed', 'filtered_out', 'failed')),
    dedup_hash  TEXT UNIQUE,
    error       TEXT
);

CREATE INDEX raw_posts_status_idx ON raw_posts (status);
CREATE INDEX raw_posts_fetched_at_idx ON raw_posts (fetched_at DESC);

-- ─── Leads ────────────────────────────────────────────────────────────────────
CREATE TABLE leads (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_post_id      UUID REFERENCES raw_posts(id),
    hn_id            INTEGER NOT NULL,
    hn_url           TEXT,
    author           TEXT,
    original_text    TEXT NOT NULL,

    -- Extracted fields
    stack            TEXT[] NOT NULL DEFAULT '{}',
    budget_min       INTEGER,
    budget_max       INTEGER,
    budget_text      TEXT,
    remote           BOOLEAN,
    timeline         TEXT,
    contact          TEXT,
    lead_type        TEXT,  -- 'contract' | 'project' | 'full-time'
    description      TEXT,

    -- Filter metadata
    is_opportunity   BOOLEAN NOT NULL DEFAULT true,
    filter_confidence FLOAT,

    posted_at        TIMESTAMPTZ,
    extracted_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    dedup_hash       TEXT UNIQUE
);

CREATE INDEX leads_posted_at_idx   ON leads (posted_at DESC);
CREATE INDEX leads_extracted_at_idx ON leads (extracted_at DESC);
CREATE INDEX leads_stack_idx       ON leads USING gin (stack);

-- ─── Per-User Lead Scores ─────────────────────────────────────────────────────
CREATE TABLE lead_scores (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id          UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    user_id          UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    score            INTEGER NOT NULL CHECK (score BETWEEN 1 AND 10),
    score_reasoning  TEXT,
    scored_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (lead_id, user_id)
);

ALTER TABLE lead_scores ENABLE ROW LEVEL SECURITY;
CREATE POLICY "users can read own scores"
    ON lead_scores FOR SELECT USING (auth.uid() = user_id);

-- ─── User Feedback ────────────────────────────────────────────────────────────
CREATE TABLE lead_feedback (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id    UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    user_id    UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    feedback   TEXT CHECK (feedback IN ('up', 'down')),
    contacted  BOOLEAN NOT NULL DEFAULT false,
    notes      TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (lead_id, user_id)
);

ALTER TABLE lead_feedback ENABLE ROW LEVEL SECURITY;
CREATE POLICY "users can manage own feedback"
    ON lead_feedback FOR ALL USING (auth.uid() = user_id);

-- ─── Email Digests ────────────────────────────────────────────────────────────
CREATE TABLE digests (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES user_profiles(id) ON DELETE CASCADE,
    sent_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    lead_ids   UUID[] NOT NULL DEFAULT '{}',
    email_id   TEXT,   -- Resend message ID
    opened_at  TIMESTAMPTZ,
    status     TEXT NOT NULL DEFAULT 'sent'
        CHECK (status IN ('sent', 'failed', 'bounced'))
);

CREATE INDEX digests_user_sent_idx ON digests (user_id, sent_at DESC);

-- ─── Helper view: leads with user context ─────────────────────────────────────
CREATE VIEW leads_with_user_context AS
SELECT
    l.*,
    ls.score,
    ls.score_reasoning,
    lf.feedback,
    lf.contacted,
    lf.notes     AS feedback_notes
FROM leads l
LEFT JOIN lead_scores  ls ON ls.lead_id = l.id AND ls.user_id = auth.uid()
LEFT JOIN lead_feedback lf ON lf.lead_id = l.id AND lf.user_id = auth.uid();

-- ─── Auto-create user_profile on signup ───────────────────────────────────────
CREATE OR REPLACE FUNCTION handle_new_user()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
    INSERT INTO user_profiles (id, email)
    VALUES (NEW.id, NEW.email)
    ON CONFLICT (id) DO NOTHING;

    INSERT INTO user_preferences (user_id)
    VALUES (NEW.id)
    ON CONFLICT (user_id) DO NOTHING;

    RETURN NEW;
END;
$$;

CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION handle_new_user();
