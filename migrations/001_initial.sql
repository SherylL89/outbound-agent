-- Creator Outreach Agent: Initial Postgres schema
-- Run once on Supabase via SQL editor or psql
-- All tables use CREATE TABLE IF NOT EXISTS for idempotency

-- =============================================
-- pilot.py tables
-- =============================================
CREATE TABLE IF NOT EXISTS creators(
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    batch TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'outreach',
    paused INTEGER NOT NULL DEFAULT 0,
    roster INTEGER NOT NULL DEFAULT 0,
    last_inbound TEXT,
    sent_count INTEGER NOT NULL DEFAULT 0,
    last_sent TEXT,
    next_due TEXT,
    gmail_thread TEXT,
    next_action TEXT NOT NULL DEFAULT 'Send initial pilot email',
    owner TEXT
);

CREATE TABLE IF NOT EXISTS events(
    id TEXT PRIMARY KEY,
    creator TEXT NOT NULL REFERENCES creators(id),
    received_at TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS actions(
    id TEXT PRIMARY KEY,
    creator TEXT NOT NULL REFERENCES creators(id),
    kind TEXT NOT NULL,
    version INTEGER NOT NULL,
    payload TEXT NOT NULL,
    hash TEXT NOT NULL,
    status TEXT NOT NULL,
    based_on TEXT,
    approved_by TEXT,
    approved_at TEXT,
    external_id TEXT,
    claim_token TEXT,
    slack_ts TEXT,
    created_at TEXT NOT NULL,
    reviewed_by TEXT,
    reviewed_at TEXT,
    final_prompt_ts TEXT,
    confirmed_version INTEGER
);

CREATE TABLE IF NOT EXISTS approvals(
    id TEXT PRIMARY KEY,
    action TEXT NOT NULL REFERENCES actions(id),
    actor TEXT NOT NULL,
    approved_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS milestones(
    creator TEXT NOT NULL REFERENCES creators(id),
    scope TEXT NOT NULL,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    evidence TEXT NOT NULL,
    PRIMARY KEY(creator, scope, name)
);

CREATE TABLE IF NOT EXISTS runs(
    slot TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    detail TEXT
);

CREATE TABLE IF NOT EXISTS audit(
    id SERIAL PRIMARY KEY,
    at TEXT NOT NULL,
    operation TEXT NOT NULL,
    detail TEXT NOT NULL
);

-- =============================================
-- tracker.py tables
-- =============================================
CREATE TABLE IF NOT EXISTS tracker_records(
    kind TEXT NOT NULL,
    id TEXT NOT NULL,
    creator TEXT NOT NULL,
    data TEXT NOT NULL,
    as_of TEXT NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY(kind, id)
);

CREATE TABLE IF NOT EXISTS tracker_reports(
    report_date TEXT PRIMARY KEY,
    spreadsheet_id TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    slack_ts TEXT
);

-- =============================================
-- negotiator.py tables
-- =============================================
CREATE TABLE IF NOT EXISTS negotiations(
    id TEXT PRIMARY KEY,
    creator TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    budget_limit REAL,
    budget_currency TEXT NOT NULL DEFAULT 'USD',
    auto_approve_pct REAL DEFAULT 1.0,
    escalation_pct REAL DEFAULT 2.0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS negotiation_rounds(
    id TEXT PRIMARY KEY,
    negotiation TEXT NOT NULL REFERENCES negotiations(id),
    seq INTEGER NOT NULL,
    state TEXT NOT NULL,
    amount REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',
    actor TEXT NOT NULL,
    notes TEXT,
    evidence TEXT,
    created_at TEXT NOT NULL
);

-- =============================================
-- meetings.py tables
-- =============================================
CREATE TABLE IF NOT EXISTS meetings(
    id TEXT PRIMARY KEY,
    creator TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'proposed',
    proposed_at TEXT NOT NULL,
    confirmed_slot TEXT,
    completed_at TEXT,
    outcome TEXT,
    pricing_discussed INTEGER NOT NULL DEFAULT 0,
    reschedule_count INTEGER NOT NULL DEFAULT 0,
    cancelled_at TEXT
);

CREATE TABLE IF NOT EXISTS meeting_slots(
    meeting TEXT NOT NULL REFERENCES meetings(id),
    slot TEXT NOT NULL,
    PRIMARY KEY(meeting, slot)
);

-- =============================================
-- contracts.py tables
-- =============================================
CREATE TABLE IF NOT EXISTS contracts(
    id TEXT PRIMARY KEY,
    creator TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    template_id TEXT,
    template_fingerprint TEXT,
    amount REAL,
    currency TEXT NOT NULL DEFAULT 'USD',
    terms TEXT,
    sent_at TEXT,
    viewed_at TEXT,
    signed_at TEXT,
    verified_at TEXT,
    nudge_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
