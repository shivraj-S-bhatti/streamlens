"""Replay reader: read events from DB in chronological order and yield batches."""

from dataclasses import dataclass
from typing import Iterator

import sqlite3

from streamlens.events.schema import Click, Impression, Session


@dataclass
class ReplayBatch:
    """One batch for replay: a session with its impressions and clicks in order."""

    session: Session
    impressions: list[Impression]
    clicks: list[Click]

    @property
    def session_id(self) -> str:
        return self.session.session_id


def _row_to_session(row: sqlite3.Row) -> Session:
    return Session(
        session_id=row["session_id"],
        user_id=row["user_id"],
        start_ts=row["start_ts"],
        device=row["device"],
        context=row["context"],
    )


def _row_to_impression(row: sqlite3.Row) -> Impression:
    return Impression(
        impression_id=row["impression_id"],
        session_id=row["session_id"],
        item_id=row["item_id"],
        slot=row["slot"],
        rank_position=row["rank_position"],
        ts=row["ts"],
        feature_ts=row["feature_ts"],
    )


def _row_to_click(row: sqlite3.Row) -> Click:
    return Click(
        click_id=row["click_id"],
        impression_id=row["impression_id"],
        session_id=row["session_id"],
        ts=row["ts"],
    )


def replay_batches_by_session(conn: sqlite3.Connection) -> Iterator[ReplayBatch]:
    """Read events from DB in chronological order; yield one ReplayBatch per session.

    Sessions are ordered by min(impression ts) per session; within a session,
    impressions and clicks are ordered by ts.
    """
    # Session order: by earliest impression ts in that session
    sessions_cur = conn.execute(
        """
        SELECT s.session_id, s.user_id, s.start_ts, s.device, s.context
        FROM sessions s
        JOIN (
            SELECT session_id, MIN(ts) AS first_ts
            FROM impressions
            GROUP BY session_id
        ) t ON s.session_id = t.session_id
        ORDER BY t.first_ts
        """
    )
    for srow in sessions_cur:
        session = _row_to_session(srow)
        imp_cur = conn.execute(
            "SELECT impression_id, session_id, item_id, slot, rank_position, ts, feature_ts "
            "FROM impressions WHERE session_id = ? ORDER BY ts",
            (session.session_id,),
        )
        impressions = [_row_to_impression(row) for row in imp_cur]
        click_cur = conn.execute(
            "SELECT click_id, impression_id, session_id, ts FROM clicks WHERE session_id = ? ORDER BY ts",
            (session.session_id,),
        )
        clicks = [_row_to_click(row) for row in click_cur]
        yield ReplayBatch(session=session, impressions=impressions, clicks=clicks)
