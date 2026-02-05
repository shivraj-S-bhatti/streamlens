"""Run auction with YAML fixture files (traffic mixes); assert expected outcomes."""

from pathlib import Path

import yaml
import pytest

from streamlens.auction import run_auction
from streamlens.auction.types import AuctionConfig, Bidder, ReserveRule, Slot


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def _load_and_run(fixture_name: str):
    path = FIXTURES_DIR / fixture_name
    with open(path, "r", encoding="utf-8") as f:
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
    reserve_rules = [ReserveRule(reserve=float(r["reserve"]), slot_id=r.get("slot_id")) for r in cfg.get("reserve_rules", [])] or None
    budget_state = cfg.get("budget_state")
    if budget_state is not None:
        budget_state = {k: float(v) for k, v in budget_state.items()}
    config = AuctionConfig(
        slots=slots,
        reserve_rules=reserve_rules or None,
        global_reserve=float(cfg.get("global_reserve", 0)),
        second_price=cfg.get("second_price", True),
        budget_state=budget_state,
    )
    return run_auction(slots, bidders, config)


def test_high_competition_fixture():
    """Fixture auction_high_competition.yaml: 3 slots, 4 bidders; deterministic allocation."""
    result = _load_and_run("auction_high_competition.yaml")
    assert len(result.allocations) == 3
    assert result.no_fill_slots == []
    slot_to_bidder = {a.slot_id: a.bidder_id for a in result.allocations}
    assert slot_to_bidder["s1"] == "b1" and slot_to_bidder["s2"] == "b2" and slot_to_bidder["s3"] == "b3"
    total_revenue = sum(a.price for a in result.allocations)
    assert total_revenue == 24.0


def test_low_competition_fixture():
    """Fixture auction_low_competition.yaml: 2 slots, 2 bidders; low bids."""
    result = _load_and_run("auction_low_competition.yaml")
    assert len(result.allocations) == 2
    assert result.allocations[0].bidder_id == "b1" and result.allocations[0].price == 1.0
    assert result.allocations[1].bidder_id == "b2" and result.allocations[1].price == 0.0


def test_budget_pacing_fixture():
    """Fixture auction_budget_pacing.yaml: b1 budget 3; wins first slot at 3, then b2 wins second."""
    result = _load_and_run("auction_budget_pacing.yaml")
    assert len(result.allocations) == 2
    assert result.allocations[0].bidder_id == "b1" and result.allocations[0].price == 3.0
    assert result.allocations[1].bidder_id == "b2" and result.allocations[1].price == 0.0
