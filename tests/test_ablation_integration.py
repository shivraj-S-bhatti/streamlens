"""Integration test: replay + ablation produces consistent metric diff."""

import tempfile
from pathlib import Path

from streamlens.ablation import run_ablation
from streamlens.events import get_connection, init_schema
from streamlens.events.db import insert_click, insert_impression, insert_session
from streamlens.events.schema import Click, Impression, Session
from streamlens.ranking import CandidateGenerator, HeuristicRanker


def test_ablation_consistent_metric_diff():
    """Run replay with fixed event log and two policies; ablation report has consistent diff."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        conn = get_connection(db_path)
        init_schema(conn)
        insert_session(conn, Session("s1", "u1", 1000))
        insert_impression(conn, Impression("i1", "s1", "item_a", 0, 0, 1001))
        insert_impression(conn, Impression("i2", "s1", "item_b", 1, 1, 1002))
        insert_click(conn, Click("c1", "i1", "s1", 1003))
        conn.commit()

        item_pool = ["item_a", "item_b", "item_c"]
        candidate_gen = CandidateGenerator(item_pool=item_pool, max_candidates=10)
        ranker_a = HeuristicRanker(seed=0)
        ranker_b = HeuristicRanker(seed=1)

        report = run_ablation(
            conn,
            candidate_gen,
            ranker_a,
            ranker_b,
            policy_a_name="h0",
            policy_b_name="h1",
            num_slots=2,
            run_failure_modes=False,
        )

        assert report.metrics_a.impressions == report.metrics_b.impressions  # same replay length
        assert report.ctr_diff == report.metrics_b.ctr - report.metrics_a.ctr
        assert report.failure_summary is None
        conn.close()
    finally:
        Path(db_path).unlink(missing_ok=True)
