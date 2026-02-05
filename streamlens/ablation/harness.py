"""Replay harness: run policy over event log, record metrics, optional failure-mode check."""

from typing import Callable, Optional

from streamlens.ablation.metrics import AblationReport, PolicyMetrics
from streamlens.events.replay import ReplayBatch, replay_batches_by_session
from streamlens.ranking.context import SessionContext
from streamlens.ranking.candidates import CandidateGenerator
from streamlens.ranking.ranker import Ranker


def run_replay(
    conn,
    candidate_gen: CandidateGenerator,
    ranker: Ranker,
    *,
    num_slots: int = 5,
    failure_mode_callback: Optional[Callable[[ReplayBatch, list[str], list], None]] = None,
) -> PolicyMetrics:
    """Run one policy over the full replay; return aggregate metrics.

    For each batch (session): get candidates -> rank -> take top num_slots.
    Clicks: item_ids that were clicked in the log (impression_id -> item_id); we count
    a click if our policy would show that item in top num_slots and it was clicked.
    failure_mode_callback(batch, ordered_items, extra) is called per batch if provided.
    """
    metrics = PolicyMetrics()

    for batch in replay_batches_by_session(conn):
        imp_id_to_item = {imp.impression_id: imp.item_id for imp in batch.impressions}
        clicked_item_ids = {imp_id_to_item[c.impression_id] for c in batch.clicks if c.impression_id in imp_id_to_item}
        prior = [imp.item_id for imp in batch.impressions]
        context = SessionContext(
            session_id=batch.session_id,
            user_id=batch.session.user_id,
            timestamp=batch.session.start_ts,
            prior_item_ids=tuple(prior),
        )
        candidates = candidate_gen.get_candidates(context)
        ordered = ranker.rank(context, candidates)[:num_slots]
        metrics.impressions += len(ordered)
        metrics.clicks += sum(1 for item_id in ordered if item_id in clicked_item_ids)
        if failure_mode_callback:
            failure_mode_callback(batch, ordered, [])
    return metrics


def run_ablation(
    conn,
    candidate_gen: CandidateGenerator,
    ranker_a: Ranker,
    ranker_b: Ranker,
    policy_a_name: str = "policy_a",
    policy_b_name: str = "policy_b",
    num_slots: int = 5,
    run_failure_modes: bool = True,
) -> AblationReport:
    """Run two policies on the same replay and compare metrics.

    If run_failure_modes is True, run failure detectors and attach a short
    summary to the report (stored in report.failure_summary if we add that field).
    """
    metrics_a = run_replay(conn, candidate_gen, ranker_a, num_slots=num_slots)
    metrics_b = run_replay(conn, candidate_gen, ranker_b, num_slots=num_slots)
    failure_summary = None
    if run_failure_modes:
        from streamlens.failure_modes import run_all_detectors
        failure_summary = run_all_detectors(conn)
    return AblationReport(
        policy_a_name=policy_a_name,
        policy_b_name=policy_b_name,
        metrics_a=metrics_a,
        metrics_b=metrics_b,
        failure_summary=failure_summary,
    )
