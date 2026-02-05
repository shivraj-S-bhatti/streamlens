"""Replay reader tests."""

import tempfile
from pathlib import Path

from streamlens.events import get_connection, init_schema
from streamlens.events.db import insert_click, insert_impression, insert_session
from streamlens.events.replay import replay_batches_by_session
from streamlens.events.schema import Click, Impression, Session


def test_replay_batches_by_session():
    """Replay yields one batch per session in chronological order."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        conn = get_connection(db_path)
        init_schema(conn)
        insert_session(conn, Session("s1", "u1", 1000))
        insert_session(conn, Session("s2", "u2", 500))  # earlier
        insert_impression(conn, Impression("i1", "s1", "item_a", 0, 0, 1001))
        insert_impression(conn, Impression("i2", "s1", "item_b", 1, 1, 1002))
        insert_impression(conn, Impression("i3", "s2", "item_c", 0, 0, 501))
        insert_click(conn, Click("c1", "i1", "s1", 1003))
        conn.commit()

        batches = list(replay_batches_by_session(conn))
        assert len(batches) == 2
        # s2 has earlier min(ts) so first
        assert batches[0].session_id == "s2"
        assert len(batches[0].impressions) == 1 and batches[0].impressions[0].item_id == "item_c"
        assert len(batches[0].clicks) == 0
        assert batches[1].session_id == "s1"
        assert len(batches[1].impressions) == 2
        assert len(batches[1].clicks) == 1 and batches[1].clicks[0].impression_id == "i1"
        conn.close()
    finally:
        Path(db_path).unlink(missing_ok=True)
