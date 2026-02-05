"""Pipeline tests: deterministic event file -> DB state."""

import sqlite3
import tempfile
from pathlib import Path

import pytest

from streamlens.events import get_connection, init_schema
from streamlens.pipeline import run_pipeline


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_pipeline_writes_events_to_db():
    """Run pipeline on deterministic NDJSON; assert row counts and key fields."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        count = run_pipeline(FIXTURES_DIR / "events_ndjson.txt", db_path=db_path)
        assert count == 6  # 2 sessions, 3 impressions, 1 click

        conn = get_connection(db_path)
        cur = conn.execute("SELECT COUNT(*) FROM sessions")
        assert cur.fetchone()[0] == 2
        cur = conn.execute("SELECT COUNT(*) FROM impressions")
        assert cur.fetchone()[0] == 3
        cur = conn.execute("SELECT COUNT(*) FROM clicks")
        assert cur.fetchone()[0] == 1

        cur = conn.execute("SELECT session_id, user_id FROM sessions ORDER BY session_id")
        rows = cur.fetchall()
        assert rows[0][0] == "sess1" and rows[0][1] == "u1"
        assert rows[1][0] == "sess2" and rows[1][1] == "u2"

        cur = conn.execute("SELECT impression_id, item_id, session_id FROM impressions ORDER BY impression_id")
        rows = cur.fetchall()
        assert (rows[0][0], rows[0][1], rows[0][2]) == ("imp1", "item_a", "sess1")
        assert (rows[1][0], rows[1][1]) == ("imp2", "item_b")
        assert (rows[2][0], rows[2][1]) == ("imp3", "item_a")

        cur = conn.execute("SELECT click_id, impression_id FROM clicks")
        row = cur.fetchone()
        assert row[0] == "clk1" and row[1] == "imp1"
        conn.close()
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_pipeline_validate_duplicate_ids_skips_duplicates():
    """With validate_duplicate_ids, duplicate IDs are skipped (no error)."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        # Same event twice in input
        with tempfile.NamedTemporaryFile(mode="w", suffix=".ndjson", delete=False) as inp:
            inp.write('{"type":"session","session_id":"s1","user_id":"u1","start_ts":1}\n')
            inp.write('{"type":"session","session_id":"s1","user_id":"u1","start_ts":1}\n')
            inp_path = inp.name
        count = run_pipeline(inp_path, db_path=db_path, validate_duplicate_ids=True)
        Path(inp_path).unlink(missing_ok=True)
        assert count == 1  # second duplicate skipped
        conn = get_connection(db_path)
        cur = conn.execute("SELECT COUNT(*) FROM sessions")
        assert cur.fetchone()[0] == 1  # only one row (second skipped)
        conn.close()
    finally:
        Path(db_path).unlink(missing_ok=True)
