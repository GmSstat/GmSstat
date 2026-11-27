-- Star Stat database schema (SQLite; PostgreSQL-compatible with minor tweaks)

CREATE TABLE IF NOT EXISTS users (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    email        TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    description  TEXT,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_projects_user ON projects(user_id);

CREATE TABLE IF NOT EXISTS datasets (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    filename     TEXT NOT NULL,
    csv_text     TEXT NOT NULL,
    n_rows       INTEGER NOT NULL,
    column_meta  TEXT NOT NULL,     -- JSON: {"col": "numeric|categorical|id_like"}
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_datasets_project ON datasets(project_id);

CREATE TABLE IF NOT EXISTS analyses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_id   INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    test_name    TEXT NOT NULL,
    params_json  TEXT NOT NULL,     -- design choices
    result_json  TEXT NOT NULL,     -- full result payload
    chart_path   TEXT,              -- /charts/xxxxx.png
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_analyses_dataset ON analyses(dataset_id);


CREATE TABLE IF NOT EXISTS ai_feedback (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_id  INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    features_json TEXT NOT NULL,    -- e.g., {"n_groups": 4, "n": 20, "normal": false}
    suggested_test TEXT NOT NULL,   -- What the AI suggested
    was_correct  INTEGER NOT NULL,  -- 1 = yes, 0 = no
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
