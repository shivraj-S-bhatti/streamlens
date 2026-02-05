#!/usr/bin/env python3
"""Run auction simulation from a YAML config (slots, bidders, reserve, budget)."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import yaml
from streamlens.auction import run_auction
from streamlens.auction.types import AuctionConfig, Bidder, ReserveRule, Slot


def main() -> int:
    p = argparse.ArgumentParser(description="Run StreamLens auction simulation")
    p.add_argument("--config", "-c", required=True, help="YAML config path (slots, bidders, reserve)")
    args = p.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    slots = [
        Slot(
            slot_id=s["slot_id"],
            reserve=float(s.get("reserve", 0)),
            allowed_bidders=set(s["allowed_bidders"]) if s.get("allowed_bidders") else None,
        )
        for s in cfg.get("slots", [])
    ]
    bidders = [
        Bidder(
            bidder_id=b["bidder_id"],
            bid=float(b["bid"]),
            budget=float(b["budget"]) if b.get("budget") is not None else None,
            max_wins_per_auction=int(b.get("max_wins_per_auction", 1)),
            allowed_slots=set(b["allowed_slots"]) if b.get("allowed_slots") else None,
            spent=float(b.get("spent", 0)),
        )
        for b in cfg.get("bidders", [])
    ]
    reserve_rules = [
        ReserveRule(reserve=float(r["reserve"]), slot_id=r.get("slot_id"))
        for r in cfg.get("reserve_rules", [])
    ]
    global_reserve = float(cfg.get("global_reserve", 0))
    second_price = cfg.get("second_price", True)
    budget_state = cfg.get("budget_state")
    if budget_state is not None:
        budget_state = {k: float(v) for k, v in budget_state.items()}

    config = AuctionConfig(
        slots=slots if slots else None,
        reserve_rules=reserve_rules or None,
        global_reserve=global_reserve,
        second_price=second_price,
        budget_state=budget_state,
    )
    result = run_auction(slots, bidders, config)

    print("Allocations:")
    for a in result.allocations:
        print(f"  slot={a.slot_id} bidder={a.bidder_id} price={a.price}")
    if result.no_fill_slots:
        print("No-fill slots:", result.no_fill_slots)
    print(f"Total revenue: {sum(a.price for a in result.allocations)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
