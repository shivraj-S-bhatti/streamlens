# StreamLens — Session-Aware Ranking + Auction Simulator

**Python, SQL, Event Pipelines**

StreamLens implements a session-aware candidate generation and ranking pipeline with offline replay and ablation tooling to compare policy changes and surface failure modes (feedback loops, cold-start, duplicate events, stale features). It also includes an ads-style auction module (reserve rules, bidder constraints, pacing/budget simulations) with deterministic test fixtures for correctness and edge cases under changing traffic mixes.

**Repository:** [https://github.com/shivraj-S-bhatti/streamlens](https://github.com/shivraj-S-bhatti/streamlens)

## Datasets

No external datasets are used. All data is **in-repo synthetic fixtures** for tests and demos:

| File | Description |
|------|-------------|
| `tests/fixtures/events_ndjson.txt` | NDJSON event stream: 2 sessions, 3 impressions, 1 click (sessions, impressions, clicks). Used by the pipeline and ablation tests. |
| `tests/fixtures/auction_high_competition.yaml` | Auction config: 3 slots, 4 bidders (high competition traffic mix). |
| `tests/fixtures/auction_low_competition.yaml` | Auction config: 2 slots, 2 bidders (low competition). |
| `tests/fixtures/auction_budget_pacing.yaml` | Auction config with `budget_state` (one bidder with limited budget) for pacing simulation. |

To run the pipeline on your own data, provide an NDJSON file with `type`/`event_type` `session`, `impression`, or `click` and the fields defined in `streamlens/events/schema.py`. The auction simulator reads any YAML with `slots`, `bidders`, optional `reserve_rules`, `global_reserve`, and `budget_state`.

## Setup

- Python 3.10+
- Install: `pip install -r requirements.txt`

## Commands

**Run event pipeline** (ingest NDJSON events into SQLite):

```bash
python -m scripts.run_pipeline --input events.ndjson [--db events.db]
```

**Run offline replay + ablation** (compare two ranking policies on the same event log):

```bash
python -m scripts.run_ablation --db events.db [--policy-a ranker_v1 --policy-b ranker_v2] [--output report.json]
```

**Run auction simulation** (from YAML config: slots, bidders, reserve, budget):

```bash
python -m scripts.run_auction_sim --config auction_config.yaml
```

## Tests

From the project root:

```bash
pytest tests/ -v
```

- **Auction:** deterministic fixtures in `tests/test_auction_fixtures.py` (reserve, one bidder, budget exhausted, max wins, traffic mixes). YAML fixtures in `tests/fixtures/auction_*.yaml` for high/low competition and budget pacing.
- **Pipeline:** `tests/test_pipeline.py` — deterministic event file → DB state (row counts, key fields).
- **Replay / ablation:** `tests/test_replay.py`, `tests/test_ablation_integration.py`.

## Layout

| Path | Description |
|------|-------------|
| `streamlens/events/` | Schema, DB access, replay reader (batches by session) |
| `streamlens/pipeline/` | Event pipeline: parse → validate → write to SQL |
| `streamlens/ranking/` | Session context, candidate generation, ranker policy interface |
| `streamlens/auction/` | Reserve rules, bidder constraints, pacing/budget, single auction |
| `streamlens/ablation/` | Replay harness, metric comparison, optional failure-mode summary |
| `streamlens/failure_modes/` | Detectors: feedback loops, cold-start, duplicates, stale features |
| `tests/` | Unit tests + deterministic fixtures (auction, pipeline, ablation) |
| `tests/fixtures/` | NDJSON events, auction YAML configs (traffic mixes) |
| `sql/` | DDL for sessions, impressions, clicks |
