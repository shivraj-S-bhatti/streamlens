"""Detectors for feedback loops, cold-start, duplicate events, stale features."""

from typing import Any

import sqlite3


def _detect_feedback_loops(conn: sqlite3.Connection) -> dict[str, Any]:
    """Detect concentration of wins in few items (same items shown repeatedly)."""
    cur = conn.execute(
        "SELECT item_id, COUNT(*) AS cnt FROM impressions GROUP BY item_id ORDER BY cnt DESC LIMIT 20"
    )
    top_items = [{"item_id": row[0], "impressions": row[1]} for row in cur]
    total = conn.execute("SELECT COUNT(*) FROM impressions").fetchone()[0]
    if not total:
        return {"feedback_loops": {"top_items": [], "concentration_ratio": 0.0}}
    top_10_count = sum(p["impressions"] for p in top_items[:10])
    return {
        "feedback_loops": {
            "top_items": top_items[:10],
            "concentration_ratio": top_10_count / total if total else 0.0,
        }
    }


def _detect_cold_start(conn: sqlite3.Connection, min_impressions: int = 5) -> dict[str, Any]:
    """Flag items/sessions with too few impressions or no clicks."""
    cur = conn.execute(
        """
        SELECT i.item_id, COUNT(DISTINCT i.impression_id) AS imp_cnt,
               COUNT(c.click_id) AS click_cnt
        FROM impressions i
        LEFT JOIN clicks c ON i.impression_id = c.impression_id
        GROUP BY i.item_id
        """
    )
    cold_items = []
    for row in cur:
        item_id, imp_cnt, click_cnt = row[0], row[1], row[2]
        if imp_cnt < min_impressions or click_cnt == 0:
            cold_items.append({"item_id": item_id, "impressions": imp_cnt, "clicks": click_cnt})
    cur_sessions = conn.execute(
        """
        SELECT s.session_id, COUNT(i.impression_id) AS imp_cnt
        FROM sessions s
        LEFT JOIN impressions i ON s.session_id = i.session_id
        GROUP BY s.session_id
        HAVING imp_cnt < ?
        """,
        (min_impressions,),
    )
    cold_sessions = [{"session_id": row[0], "impressions": row[1]} for row in cur_sessions]
    return {
        "cold_start": {
            "cold_items": cold_items[:50],
            "cold_sessions": cold_sessions[:50],
            "min_impressions_threshold": min_impressions,
        }
    }


def _detect_duplicate_events(conn: sqlite3.Connection) -> dict[str, Any]:
    """Count duplicates by (session_id, ts, item_id) for impressions."""
    cur = conn.execute(
        """
        SELECT session_id, ts, item_id, COUNT(*) AS cnt
        FROM impressions
        GROUP BY session_id, ts, item_id
        HAVING cnt > 1
        """
    )
    dupes = [{"session_id": r[0], "ts": r[1], "item_id": r[2], "count": r[3]} for r in cur]
    total_impressions = conn.execute("SELECT COUNT(*) FROM impressions").fetchone()[0]
    return {
        "duplicate_events": {
            "duplicate_groups": dupes[:50],
            "total_impressions": total_impressions,
            "duplicate_group_count": len(dupes),
        }
    }


def _detect_stale_features(conn: sqlite3.Connection, max_age_sec: int = 3600) -> dict[str, Any]:
    """Flag impressions where feature_ts is older than threshold (stale features)."""
    cur = conn.execute(
        """
        SELECT impression_id, ts, feature_ts,
               (ts - COALESCE(feature_ts, ts)) AS age_sec
        FROM impressions
        WHERE feature_ts IS NOT NULL AND (ts - feature_ts) > ?
        LIMIT 100
        """,
        (max_age_sec,),
    )
    stale = [{"impression_id": r[0], "ts": r[1], "feature_ts": r[2], "age_sec": r[3]} for r in cur]
    total_with_feature_ts = conn.execute(
        "SELECT COUNT(*) FROM impressions WHERE feature_ts IS NOT NULL"
    ).fetchone()[0]
    return {
        "stale_features": {
            "stale_count": len(stale),
            "sample": stale[:20],
            "max_age_sec_threshold": max_age_sec,
            "total_with_feature_ts": total_with_feature_ts,
        }
    }


def run_all_detectors(
    conn: sqlite3.Connection,
    *,
    min_impressions_cold: int = 5,
    stale_threshold_sec: int = 3600,
) -> dict[str, Any]:
    """Run all failure-mode detectors and return a short summary."""
    out = {}
    out.update(_detect_feedback_loops(conn))
    out.update(_detect_cold_start(conn, min_impressions=min_impressions_cold))
    out.update(_detect_duplicate_events(conn))
    out.update(_detect_stale_features(conn, max_age_sec=stale_threshold_sec))
    return out
