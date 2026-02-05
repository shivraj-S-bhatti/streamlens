-- StreamLens event schema (SQLite-compatible).
-- Sessions, impressions, and clicks for offline replay and ablation.

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    start_ts INTEGER NOT NULL,
    device TEXT,
    context TEXT
);

CREATE TABLE IF NOT EXISTS impressions (
    impression_id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    slot INTEGER NOT NULL,
    rank_position INTEGER NOT NULL,
    ts INTEGER NOT NULL,
    feature_ts INTEGER,
    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
);

CREATE TABLE IF NOT EXISTS clicks (
    click_id TEXT PRIMARY KEY,
    impression_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    ts INTEGER NOT NULL,
    FOREIGN KEY (impression_id) REFERENCES impressions(impression_id),
    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
);

CREATE INDEX IF NOT EXISTS idx_impressions_session_ts ON impressions(session_id, ts);
CREATE INDEX IF NOT EXISTS idx_impressions_ts ON impressions(ts);
CREATE INDEX IF NOT EXISTS idx_clicks_impression ON clicks(impression_id);
CREATE INDEX IF NOT EXISTS idx_clicks_session_ts ON clicks(session_id, ts);
