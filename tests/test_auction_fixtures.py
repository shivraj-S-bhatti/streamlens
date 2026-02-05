"""Deterministic auction tests: fixed bidders, reserve, slots; edge cases and traffic mixes."""

import pytest

from streamlens.auction import run_auction
from streamlens.auction.types import AuctionConfig, Bidder, ReserveRule, Slot


# ---- Fixtures: fixed bidders, slots, reserve ----

SLOTS_3 = [
    Slot(slot_id="s1", reserve=0.0),
    Slot(slot_id="s2", reserve=0.0),
    Slot(slot_id="s3", reserve=0.0),
]

BIDDERS_HIGH_COMPETITION = [
    Bidder("b1", 10.0),
    Bidder("b2", 9.0),
    Bidder("b3", 8.0),
    Bidder("b4", 7.0),
]

BIDDERS_ONE_ABOVE_RESERVE = [
    Bidder("b1", 5.0),
    Bidder("b2", 1.0),
]

BIDDERS_BUDGET_CAP = [
    Bidder("b1", 10.0, budget=3.0, spent=0.0),
    Bidder("b2", 5.0),
]

BIDDERS_MAX_WINS_ONE = [
    Bidder("b1", 10.0, max_wins_per_auction=1),
    Bidder("b2", 9.0, max_wins_per_auction=1),
    Bidder("b3", 8.0, max_wins_per_auction=1),
]


def test_auction_high_competition_three_slots():
    """High competition: 4 bidders, 3 slots; second-price allocation."""
    result = run_auction(SLOTS_3, BIDDERS_HIGH_COMPETITION)
    assert len(result.allocations) == 3
    assert result.no_fill_slots == []
    # s1: b1 wins, price = max(reserve, 9) = 9
    # s2: b2 wins, price = 8
    # s3: b3 wins, price = 7
    slot_to_bidder = {a.slot_id: (a.bidder_id, a.price) for a in result.allocations}
    assert slot_to_bidder["s1"] == ("b1", 9.0)
    assert slot_to_bidder["s2"] == ("b2", 8.0)
    assert slot_to_bidder["s3"] == ("b3", 7.0)
    assert sum(a.price for a in result.allocations) == 24.0


def test_auction_no_bidder_above_reserve():
    """Reserve above all bids: no fill."""
    slots = [Slot("s1", reserve=10.0)]
    bidders = [Bidder("b1", 5.0)]
    result = run_auction(slots, bidders)
    assert result.allocations == []
    assert result.no_fill_slots == ["s1"]


def test_auction_one_bidder_above_reserve():
    """Only one bidder above reserve; wins at reserve."""
    slots = [Slot("s1", reserve=2.0)]
    result = run_auction(slots, BIDDERS_ONE_ABOVE_RESERVE)
    assert len(result.allocations) == 1
    assert result.allocations[0].bidder_id == "b1"
    assert result.allocations[0].price == 2.0
    assert result.no_fill_slots == []


def test_auction_budget_exhausted_mid_auction():
    """b1 has budget 3; wins first slot at second price (2.0), then cannot win more."""
    slots = [Slot("s1", reserve=0.0), Slot("s2", reserve=0.0)]
    config = AuctionConfig(slots=slots, budget_state={"b1": 3.0, "b2": 100.0})
    bidders = [Bidder("b1", 10.0), Bidder("b2", 5.0)]
    result = run_auction(slots, bidders, config)
    assert len(result.allocations) == 2
    # s1: b1 wins, price = 5 (second price); budget_state b1 -> 3 - 5 = -2? No, we cap price at min(second_price, remaining)
    # So b1 pays 3 (remaining), then b1 has 0 left; s2: b2 wins at reserve 0
    slot_to_bidder = {a.slot_id: a.bidder_id for a in result.allocations}
    assert slot_to_bidder["s1"] == "b1"
    assert slot_to_bidder["s2"] == "b2"
    assert result.allocations[0].price == 3.0  # capped by budget
    assert result.allocations[1].price == 0.0


def test_auction_max_wins_per_auction():
    """Each bidder at most one win; 3 slots, 3 bidders."""
    result = run_auction(SLOTS_3, BIDDERS_MAX_WINS_ONE)
    assert len(result.allocations) == 3
    bidder_wins = [a.bidder_id for a in result.allocations]
    assert len(set(bidder_wins)) == 3


def test_auction_reserve_rules_per_slot():
    """Per-slot reserve overrides global. s2 has reserve 5; b2 bid 3 so ineligible; b1 already won s1 so max 1 win; s2 no-fill."""
    slots = [
        Slot("s1", reserve=0.0),
        Slot("s2", reserve=0.0),
    ]
    config = AuctionConfig(
        slots=slots,
        reserve_rules=[ReserveRule(1.0, "s1"), ReserveRule(5.0, "s2")],
        global_reserve=0.0,
    )
    bidders = [Bidder("b1", 10.0), Bidder("b2", 3.0)]
    result = run_auction(slots, bidders, config)
    assert len(result.allocations) == 1
    assert result.allocations[0].slot_id == "s1" and result.allocations[0].price == 3.0
    assert "s2" in result.no_fill_slots


def test_auction_traffic_mix_low_competition():
    """Traffic mix: low competition (few bidders, low bids)."""
    slots = [Slot("s1", reserve=0.0), Slot("s2", reserve=0.0)]
    bidders = [Bidder("b1", 2.0), Bidder("b2", 1.0)]
    result = run_auction(slots, bidders)
    assert len(result.allocations) == 2
    assert result.allocations[0].bidder_id == "b1" and result.allocations[0].price == 1.0
    assert result.allocations[1].bidder_id == "b2" and result.allocations[1].price == 0.0


def test_auction_traffic_mix_high_bid_distribution():
    """Traffic mix: high bid spread (one dominant bidder)."""
    slots = [Slot("s1", reserve=0.0)]
    bidders = [Bidder("b1", 100.0), Bidder("b2", 1.0)]
    result = run_auction(slots, bidders)
    assert len(result.allocations) == 1
    assert result.allocations[0].bidder_id == "b1"
    assert result.allocations[0].price == 1.0  # second price
