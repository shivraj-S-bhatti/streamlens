"""Auction types: slots, bidders, reserve rules, config."""

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class Slot:
    """A single slot (position) in the auction."""

    slot_id: str
    reserve: float = 0.0
    allowed_bidders: Optional[set[str]] = None  # None = all allowed


@dataclass
class Bidder:
    """A bidder with bid and optional budget/constraints."""

    bidder_id: str
    bid: float
    budget: Optional[float] = None
    max_wins_per_auction: int = 1
    allowed_slots: Optional[set[str]] = None  # None = all slots
    spent: float = 0.0


@dataclass
class ReserveRule:
    """Reserve price rule: global or per-slot."""

    reserve: float
    slot_id: Optional[str] = None  # None = global default


@dataclass
class AuctionConfig:
    """Configuration for a single auction run."""

    slots: list[Slot] = field(default_factory=list)
    reserve_rules: list[ReserveRule] = field(default_factory=list)
    global_reserve: float = 0.0
    second_price: bool = True
    # Pacing/budget: optional state updater after auction (for simulation)
    budget_state: Optional[dict[str, float]] = None  # bidder_id -> remaining budget


@dataclass
class Allocation:
    """One (slot_id, bidder_id, price) assignment."""

    slot_id: str
    bidder_id: str
    price: float


@dataclass
class AuctionResult:
    """Result of run_auction: allocation and prices."""

    allocations: list[Allocation]
    no_fill_slots: list[str]  # slots with no valid bidder above reserve
