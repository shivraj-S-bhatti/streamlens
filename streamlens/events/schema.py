"""Event data types for sessions, impressions, and clicks."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Session:
    """A user session."""

    session_id: str
    user_id: str
    start_ts: int
    device: Optional[str] = None
    context: Optional[str] = None


@dataclass
class Impression:
    """A single impression (item shown at a slot)."""

    impression_id: str
    session_id: str
    item_id: str
    slot: int
    rank_position: int
    ts: int
    feature_ts: Optional[int] = None


@dataclass
class Click:
    """A click on an impression."""

    click_id: str
    impression_id: str
    session_id: str
    ts: int
