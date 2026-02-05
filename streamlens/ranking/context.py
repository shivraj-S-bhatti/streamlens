"""Session context for candidate generation and ranking."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class SessionContext:
    """Context for a single session: prior items, user, timestamp."""

    session_id: str
    user_id: Optional[str] = None
    timestamp: int = 0
    prior_item_ids: tuple[str, ...] = ()

    def with_prior_items(self, item_ids: list[str]) -> "SessionContext":
        """Return a new context with prior_item_ids set (e.g. after showing more items)."""
        return SessionContext(
            session_id=self.session_id,
            user_id=self.user_id,
            timestamp=self.timestamp,
            prior_item_ids=tuple(item_ids),
        )
