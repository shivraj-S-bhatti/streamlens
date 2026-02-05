"""Single auction: reserve, constraints, second-price, pacing/budget."""

from streamlens.auction.types import (
    Allocation,
    AuctionConfig,
    AuctionResult,
    Bidder,
    ReserveRule,
    Slot,
)


def _reserve_for_slot(slot: Slot, config: AuctionConfig) -> float:
    """Return reserve price for a slot (config rule > slot.reserve > global)."""
    for rule in (config.reserve_rules or []):
        if rule.slot_id is None or rule.slot_id == slot.slot_id:
            return rule.reserve
    if slot.reserve > 0:
        return slot.reserve
    return config.global_reserve


def _effective_bid(bidder: Bidder, slot: Slot, config: AuctionConfig) -> float | None:
    """Return effective bid for ranking, or None if ineligible. Budget only skips when remaining <= 0."""
    if bidder.bid <= 0:
        return None
    reserve = _reserve_for_slot(slot, config)
    if bidder.bid < reserve:
        return None
    if slot.allowed_bidders is not None and bidder.bidder_id not in slot.allowed_bidders:
        return None
    if bidder.allowed_slots is not None and slot.slot_id not in bidder.allowed_slots:
        return None
    if config.budget_state is not None and bidder.bidder_id in config.budget_state:
        if config.budget_state[bidder.bidder_id] <= 0:
            return None
    if bidder.budget is not None and bidder.spent >= bidder.budget:
        return None
    return bidder.bid


def run_auction(
    slots: list[Slot],
    bidders: list[Bidder],
    config: AuctionConfig | None = None,
) -> AuctionResult:
    """Run a single auction: allocate slots to bidders, second-price (or first).

    - Slots are processed in order; each slot gets the highest eligible bidder
      that hasn't already won max_wins_per_auction times in this auction.
    - Reserve: bidders below reserve are ineligible for that slot.
    - Second price: winner pays max(reserve, second-highest bid) if config.second_price.
    - Budget state: if config.budget_state is provided, winning spend is deducted
      (caller can pass a copy for simulation).
    """
    config = config or AuctionConfig()
    effective_slots = config.slots if config.slots else slots

    allocations: list[Allocation] = []
    no_fill_slots: list[str] = []
    wins_per_bidder: dict[str, int] = {b.bidder_id: 0 for b in bidders}

    for slot in effective_slots:
        reserve = _reserve_for_slot(slot, config)
        # Eligible bidders: effective bid >= reserve, under win limit, under budget
        eligible: list[tuple[Bidder, float]] = []
        for b in bidders:
            if wins_per_bidder[b.bidder_id] >= b.max_wins_per_auction:
                continue
            eff = _effective_bid(b, slot, config)
            if eff is not None and eff >= reserve:
                eligible.append((b, eff))

        if not eligible:
            no_fill_slots.append(slot.slot_id)
            continue

        # Sort by effective bid descending; winner = first, price = second or reserve
        eligible.sort(key=lambda x: (x[1], x[0].bidder_id), reverse=True)
        winner, win_bid = eligible[0]
        second_bid = eligible[1][1] if len(eligible) > 1 else reserve
        price = max(reserve, second_bid) if config.second_price else win_bid

        # Budget cap: price cannot exceed remaining
        if config.budget_state is not None and winner.bidder_id in config.budget_state:
            price = min(price, config.budget_state[winner.bidder_id])
            config.budget_state[winner.bidder_id] -= price

        allocations.append(Allocation(slot_id=slot.slot_id, bidder_id=winner.bidder_id, price=price))
        wins_per_bidder[winner.bidder_id] += 1

    return AuctionResult(allocations=allocations, no_fill_slots=no_fill_slots)
