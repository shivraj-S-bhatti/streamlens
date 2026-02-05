"""Ranker policy interface: score candidates and return ordered list."""

from abc import ABC, abstractmethod
from typing import Protocol

from streamlens.ranking.context import SessionContext


class Ranker(Protocol):
    """Policy interface for ablation: rank(session_context, candidates) -> ordered list."""

    def rank(self, context: SessionContext, candidates: list[str]) -> list[str]:
        """Return candidates in display order (highest score first)."""
        ...


def rank(ranker: Ranker, context: SessionContext, candidates: list[str]) -> list[str]:
    """Convenience: call ranker.rank(context, candidates)."""
    return ranker.rank(context, candidates)


class HeuristicRanker:
    """Simple heuristic ranker: score by a deterministic function (e.g. item_id hash)."""

    def __init__(self, seed: int = 0):
        self._seed = seed

    def rank(self, context: SessionContext, candidates: list[str]) -> list[str]:
        """Rank by hash(item_id + seed) descending so order is deterministic."""
        return sorted(candidates, key=lambda x: (hash((x, self._seed)) % (2**31), x), reverse=True)


class RandomRanker:
    """Deterministic 'random' ranker using seed for reproducible ablation."""

    def __init__(self, seed: int = 42):
        self._seed = seed

    def rank(self, context: SessionContext, candidates: list[str]) -> list[str]:
        import random
        out = list(candidates)
        rng = random.Random(self._seed + hash(context.session_id) + context.timestamp)
        rng.shuffle(out)
        return out
