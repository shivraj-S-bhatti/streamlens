"""Failure mode detectors: feedback loops, cold-start, duplicates, stale features."""

from streamlens.failure_modes.detectors import run_all_detectors

__all__ = ["run_all_detectors"]
