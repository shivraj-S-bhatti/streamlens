#!/usr/bin/env python3
"""Run offline replay + ablation: compare two ranking policies on the same event log."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from streamlens.ablation import run_ablation
from streamlens.events import get_connection
from streamlens.ranking import CandidateGenerator, HeuristicRanker, RandomRanker


def main() -> int:
    p = argparse.ArgumentParser(description="Run StreamLens ablation (policy comparison)")
    p.add_argument("--db", "-d", required=True, help="SQLite DB path with events")
    p.add_argument("--policy-a", default="ranker_v1", help="Policy A name")
    p.add_argument("--policy-b", default="ranker_v2", help="Policy B name")
    p.add_argument("--num-slots", type=int, default=5, help="Slots per session")
    p.add_argument("--no-failure-modes", action="store_true", help="Skip failure-mode detectors")
    p.add_argument("--output", "-o", default=None, help="Write report JSON here")
    args = p.parse_args()

    conn = get_connection(args.db)
    # Policies: HeuristicRanker(seed=0) vs HeuristicRanker(seed=1) for deterministic diff
    ranker_a = HeuristicRanker(seed=0)
    ranker_b = HeuristicRanker(seed=1)
    # Item pool from DB
    cur = conn.execute("SELECT DISTINCT item_id FROM impressions")
    item_pool = [row[0] for row in cur]
    candidate_gen = CandidateGenerator(item_pool=item_pool, max_candidates=50)

    report = run_ablation(
        conn,
        candidate_gen,
        ranker_a,
        ranker_b,
        policy_a_name=args.policy_a,
        policy_b_name=args.policy_b,
        num_slots=args.num_slots,
        run_failure_modes=not args.no_failure_modes,
    )

    print(f"Policy A ({report.policy_a_name}): CTR={report.metrics_a.ctr:.4f} impressions={report.metrics_a.impressions}")
    print(f"Policy B ({report.policy_b_name}): CTR={report.metrics_b.ctr:.4f} impressions={report.metrics_b.impressions}")
    print(f"CTR diff (B - A): {report.ctr_diff:.4f}")
    if report.failure_summary:
        print("Failure summary:", json.dumps(report.failure_summary, indent=2)[:500] + "...")

    if args.output:
        out = {
            "policy_a": report.policy_a_name,
            "policy_b": report.policy_b_name,
            "metrics_a": {"ctr": report.metrics_a.ctr, "impressions": report.metrics_a.impressions, "clicks": report.metrics_a.clicks},
            "metrics_b": {"ctr": report.metrics_b.ctr, "impressions": report.metrics_b.impressions, "clicks": report.metrics_b.clicks},
            "ctr_diff": report.ctr_diff,
            "failure_summary": report.failure_summary,
        }
        Path(args.output).write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(f"Wrote report to {args.output}")

    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
