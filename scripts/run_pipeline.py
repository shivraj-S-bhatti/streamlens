#!/usr/bin/env python3
"""Run event pipeline: read NDJSON from input, validate, write to SQLite."""

import argparse
import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from streamlens.pipeline import run_pipeline


def main() -> int:
    p = argparse.ArgumentParser(description="Run StreamLens event pipeline")
    p.add_argument("--input", "-i", required=True, help="Input NDJSON file (events)")
    p.add_argument("--db", "-d", default=None, help="SQLite DB path (default: in-memory)")
    p.add_argument("--no-validate-ids", action="store_true", help="Allow duplicate IDs (replace)")
    args = p.parse_args()
    count = run_pipeline(
        args.input,
        db_path=args.db,
        validate_duplicate_ids=not args.no_validate_ids,
    )
    print(f"Wrote {count} events to DB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
