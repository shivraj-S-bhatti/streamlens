"""Thin DB access layer (SQLite by default; swappable)."""

import sqlite3
from pathlib import Path
from typing import Optional

from streamlens.events.schema import Click, Impression, Session


def get_connection(path: Optional[str] = None) -> sqlite3.Connection:
    """Return a connection to the event DB. Default: in-memory if path is None."""
    db_path = path or ":memory:"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create tables from DDL."""
    schema_path = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"
    ddl = schema_path.read_text()
    conn.executescript(ddl)
    conn.commit()


def insert_session(conn: sqlite3.Connection, s: Session) -> None:
    """Insert a session row."""
    conn.execute(
        "INSERT OR REPLACE INTO sessions (session_id, user_id, start_ts, device, context) VALUES (?, ?, ?, ?, ?)",
        (s.session_id, s.user_id, s.start_ts, s.device, s.context),
    )


def insert_impression(conn: sqlite3.Connection, i: Impression) -> None:
    """Insert an impression row."""
    conn.execute(
        """INSERT OR REPLACE INTO impressions
           (impression_id, session_id, item_id, slot, rank_position, ts, feature_ts)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (i.impression_id, i.session_id, i.item_id, i.slot, i.rank_position, i.ts, i.feature_ts),
    )


def insert_click(conn: sqlite3.Connection, c: Click) -> None:
    """Insert a click row."""
    conn.execute(
        "INSERT OR REPLACE INTO clicks (click_id, impression_id, session_id, ts) VALUES (?, ?, ?, ?)",
        (c.click_id, c.impression_id, c.session_id, c.ts),
    )
