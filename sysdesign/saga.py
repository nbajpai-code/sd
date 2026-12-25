"""Distributed saga compensation probability and outbox end-to-end latency estimator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, Sequence


@dataclass(frozen=True)
class SagaStep:
    """Single microservice step in a distributed saga workflow."""

    name: str
    latency_ms: float
    compensation_ms: float
    failure_probability: float


@dataclass(frozen=True)
class SagaAnalysis:
    """End-to-end saga success probability, rollback risk, and expected latency."""

    step_count: int
    end_to_end_success_prob: float
    rollback_probability: float
    happy_path_latency_ms: float
    expected_latency_ms: float
    weakest_step: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def analyze_saga(steps: Sequence[SagaStep], outbox_poll_overhead_ms: float = 5.0) -> SagaAnalysis:
    """Compute distributed saga success probability, rollback probability, and expected latency."""
    if not steps:
        raise ValueError("steps sequence cannot be empty.")
    if outbox_poll_overhead_ms < 0:
        raise ValueError("outbox_poll_overhead_ms must be non-negative.")

    for s in steps:
        if s.latency_ms < 0 or s.compensation_ms < 0:
            raise ValueError("latency_ms and compensation_ms must be non-negative.")
        if not (0.0 <= s.failure_probability <= 1.0):
            raise ValueError("failure_probability must be in [0.0, 1.0].")

    happy_ms = sum(s.latency_ms + outbox_poll_overhead_ms for s in steps)
    prob_reach = 1.0
    expected_ms = 0.0
    cum_forward = 0.0
    cum_comp = 0.0

    for s in steps:
        p_fail_here = prob_reach * s.failure_probability
        # If step fails, we pay forward latency up to here + compensating previous completed steps
        expected_ms += p_fail_here * (cum_forward + s.latency_ms + cum_comp)
        prob_reach *= (1.0 - s.failure_probability)
        cum_forward += s.latency_ms + outbox_poll_overhead_ms
        cum_comp += s.compensation_ms

    # Add happy-path completion contribution
    expected_ms += prob_reach * happy_ms
    weakest = max(steps, key=lambda s: s.failure_probability).name

    return SagaAnalysis(
        step_count=len(steps),
        end_to_end_success_prob=round(prob_reach, 5),
        rollback_probability=round(1.0 - prob_reach, 5),
        happy_path_latency_ms=round(happy_ms, 2),
        expected_latency_ms=round(expected_ms, 2),
        weakest_step=weakest,
    )
