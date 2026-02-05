"""Metrics for ablation: CTR, revenue, wins per bidder."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PolicyMetrics:
    """Aggregate metrics for one policy over a replay."""

    impressions: int = 0
    clicks: int = 0
    revenue: float = 0.0
    wins_per_bidder: dict[str, int] = field(default_factory=dict)

    @property
    def ctr(self) -> float:
        if self.impressions == 0:
            return 0.0
        return self.clicks / self.impressions


@dataclass
class AblationReport:
    """Comparison of two (or more) policies."""

    policy_a_name: str
    policy_b_name: str
    metrics_a: PolicyMetrics
    metrics_b: PolicyMetrics
    failure_summary: Optional[dict] = None

    @property
    def ctr_diff(self) -> float:
        return self.metrics_b.ctr - self.metrics_a.ctr

    @property
    def revenue_diff(self) -> float:
        return self.metrics_b.revenue - self.metrics_a.revenue
