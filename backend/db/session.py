"""
SQLite session helper. One file, zero ORM overhead.
For migration to PostgreSQL later: swap `sqlite3` for `psycopg2`, no code changes elsewhere.
"""

import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path.home() / ".starstat" / "starstat.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # rows behave like dicts
    conn.execute("PRAGMA foreign_keys = ON") # enforce FK constraints
    return conn


def init_db() -> None:
    """Run once at app startup. Also seeds the default user if missing."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA_PATH.read_text())
        # Seed the default user (id=1) — required for FK on projects
        existing = conn.execute("SELECT id FROM users WHERE id = 1").fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO users (id, email, password_hash) VALUES (?, ?, ?)",
                (1, "default@starstat.local", "!placeholder!"),
            )


# ---------- convenience helpers ----------

def create_project(user_id: int, name: str, description: str = "") -> int:
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO projects (user_id, name, description) VALUES (?, ?, ?)",
            (user_id, name, description),
        )
        return cur.lastrowid


def list_projects(user_id: int) -> list[dict]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT id, name, description, created_at FROM projects "
            "WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_project(project_id: int) -> dict | None:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        return dict(row) if row else None


def create_dataset(project_id: int, filename: str, csv_text: str,
                   column_meta: dict[str, str]) -> int:
    n_rows = max(0, len(csv_text.strip().splitlines()) - 1)
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO datasets (project_id, filename, csv_text, n_rows, column_meta) "
            "VALUES (?, ?, ?, ?, ?)",
            (project_id, filename, csv_text, n_rows, json.dumps(column_meta)),
        )
        return cur.lastrowid


def get_dataset(dataset_id: int) -> dict | None:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["column_meta"] = json.loads(d["column_meta"])
        return d


def save_analysis(dataset_id: int, test_name: str,
                  params: dict, result: dict,
                  chart_path: str | None) -> int:
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO analyses (dataset_id, test_name, params_json, result_json, chart_path) "
            "VALUES (?, ?, ?, ?, ?)",
            (dataset_id, test_name, json.dumps(params),
             json.dumps(result), chart_path),
        )
        return cur.lastrowid


def list_analyses(dataset_id: int) -> list[dict]:
    with get_conn() as c:
        rows = c.execute(
            "SELECT id, test_name, params_json, result_json, chart_path, created_at "
            "FROM analyses WHERE dataset_id = ? ORDER BY created_at DESC",
            (dataset_id,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["params"] = json.loads(d.pop("params_json"))
            d["result"] = json.loads(d.pop("result_json"))
            out.append(d)
        return out


def get_analysis(analysis_id: int) -> dict | None:
    with get_conn() as c:
        row = c.execute(
            "SELECT * FROM analyses WHERE id = ?", (analysis_id,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["params"] = json.loads(d.pop("params_json"))
        d["result"] = json.loads(d.pop("result_json"))
        return d
