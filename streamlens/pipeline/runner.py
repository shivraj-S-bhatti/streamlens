"""Pipeline runner: consume event stream, validate, write to SQL."""

import json
from pathlib import Path
from typing import BinaryIO, Iterator, TextIO

from streamlens.events.db import (
    get_connection,
    init_schema,
    insert_click,
    insert_impression,
    insert_session,
)
from streamlens.events.schema import Click, Impression, Session


def _parse_session(obj: dict) -> Session:
    return Session(
        session_id=str(obj["session_id"]),
        user_id=str(obj["user_id"]),
        start_ts=int(obj["start_ts"]),
        device=obj.get("device"),
        context=obj.get("context"),
    )


def _parse_impression(obj: dict) -> Impression:
    return Impression(
        impression_id=str(obj["impression_id"]),
        session_id=str(obj["session_id"]),
        item_id=str(obj["item_id"]),
        slot=int(obj["slot"]),
        rank_position=int(obj["rank_position"]),
        ts=int(obj["ts"]),
        feature_ts=obj.get("feature_ts"),
    )


def _parse_click(obj: dict) -> Click:
    return Click(
        click_id=str(obj["click_id"]),
        impression_id=str(obj["impression_id"]),
        session_id=str(obj["session_id"]),
        ts=int(obj["ts"]),
    )


def _events_from_json_stream(stream: TextIO) -> Iterator[Session | Impression | Click]:
    """Yield Session, Impression, or Click from NDJSON (one JSON object per line)."""
    for line in stream:
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        kind = obj.get("type") or obj.get("event_type")
        if kind == "session":
            yield _parse_session(obj)
        elif kind == "impression":
            yield _parse_impression(obj)
        elif kind == "click":
            yield _parse_click(obj)
        else:
            raise ValueError(f"Unknown event type: {kind}")


def run_pipeline(
    input_path: str | Path,
    db_path: str | None = None,
    *,
    validate_duplicate_ids: bool = True,
) -> int:
    """Run pipeline: read events from input (NDJSON), validate, write to DB.

    Returns number of events written. If validate_duplicate_ids is True, skips
    inserting duplicate primary keys (no error); otherwise uses INSERT OR REPLACE.
    """
    conn = get_connection(db_path)
    init_schema(conn)
    seen_ids: set[tuple[str, str]] = set()  # (table, id)
    count = 0

    path = Path(input_path)
    with path.open("r", encoding="utf-8") as f:
        for event in _events_from_json_stream(f):
            if isinstance(event, Session):
                if validate_duplicate_ids and ("session", event.session_id) in seen_ids:
                    continue
                seen_ids.add(("session", event.session_id))
                insert_session(conn, event)
            elif isinstance(event, Impression):
                if validate_duplicate_ids and ("impression", event.impression_id) in seen_ids:
                    continue
                seen_ids.add(("impression", event.impression_id))
                insert_impression(conn, event)
            elif isinstance(event, Click):
                if validate_duplicate_ids and ("click", event.click_id) in seen_ids:
                    continue
                seen_ids.add(("click", event.click_id))
                insert_click(conn, event)
            count += 1

    conn.commit()
    conn.close()
    return count
