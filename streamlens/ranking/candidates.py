"""Candidate generation: given session context, return candidate item IDs."""

from typing import AbstractSet

from streamlens.ranking.context import SessionContext


class CandidateGenerator:
    """Session-aware candidate generator.

    Uses a static item pool and optionally filters by session history
    to simulate session-awareness (e.g. avoid repeating recently shown items).
    """

    def __init__(
        self,
        item_pool: list[str] | None = None,
        max_candidates: int = 50,
        exclude_shown_in_session: bool = True,
    ):
        self._pool = list(item_pool or [])
        self._max_candidates = max_candidates
        self._exclude_shown = exclude_shown_in_session

    def get_candidates(self, context: SessionContext) -> list[str]:
        """Return candidate item IDs for this session context."""
        excluded: AbstractSet[str] = set(context.prior_item_ids) if self._exclude_shown else set()
        candidates = [i for i in self._pool if i not in excluded]
        return candidates[: self._max_candidates]
