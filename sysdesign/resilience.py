"""Distributed Systems Resilience Simulator: Rate Limiter, Circuit Breaker & Raft Quorum.

Zero-dependency (Python 3.9+ stdlib):
- Deterministic Token Bucket rate limiter (virtual clock)
- Three-state Circuit Breaker (CLOSED -> OPEN -> HALF_OPEN -> CLOSED)
- Raft / Paxos quorum fault-tolerance & split-brain safety analyzer
- Deterministic SHA-256 architecture resilience attestation digest
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class TokenBucket:
    capacity: float
    refill_rate_per_sec: float
    tokens: float | None = None
    last_ts: float = 0.0

    def __post_init__(self) -> None:
        if self.capacity <= 0 or self.refill_rate_per_sec <= 0:
            raise ValueError("capacity and refill_rate_per_sec must be > 0")
        if self.tokens is None:
            self.tokens = self.capacity

    def allow(self, now_sec: float, cost: float = 1.0) -> bool:
        if now_sec < self.last_ts:
            raise ValueError("now_sec must be monotonic")
        elapsed = now_sec - self.last_ts
        self.tokens = min(self.capacity, float(self.tokens) + elapsed * self.refill_rate_per_sec)
        self.last_ts = now_sec
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


@dataclass
class CircuitBreaker:
    failure_threshold: int = 3
    recovery_timeout_sec: float = 30.0
    state: str = "CLOSED"
    failure_count: int = 0
    opened_at: float | None = None

    def allow_request(self, now_sec: float) -> bool:
        if self.state == "CLOSED":
            return True
        if self.state == "OPEN":
            if self.opened_at is not None and (now_sec - self.opened_at) >= self.recovery_timeout_sec:
                self.state = "HALF_OPEN"
                return True
            return False
        return True  # HALF_OPEN allows probe

    def record_success(self) -> None:
        self.failure_count = 0
        self.state = "CLOSED"
        self.opened_at = None

    def record_failure(self, now_sec: float) -> None:
        self.failure_count += 1
        if self.state == "HALF_OPEN" or self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            self.opened_at = now_sec


def analyze_raft_quorum(cluster_size: int) -> Dict[str, Any]:
    """Analyze consensus quorum size, fault tolerance, and odd-size recommendation."""
    if cluster_size < 1:
        raise ValueError("cluster_size must be >= 1")
    quorum = (cluster_size // 2) + 1
    fault_tolerance = (cluster_size - 1) // 2
    even_size_warning = cluster_size % 2 == 0
    return {
        "cluster_size": cluster_size,
        "quorum_required": quorum,
        "max_node_failures_tolerated": fault_tolerance,
        "even_size_split_brain_inefficiency": even_size_warning,
        "recommended_size": cluster_size + 1 if even_size_warning else cluster_size,
    }


def run_resilience_audit(cluster_size: int = 5) -> Dict[str, Any]:
    """Run an end-to-end resilience simulation and emit a SHA-256 attested summary."""
    bucket = TokenBucket(capacity=5.0, refill_rate_per_sec=2.0)
    allowed_burst = sum(1 for _ in range(8) if bucket.allow(0.0))
    allowed_after_refill = int(bucket.allow(1.0))

    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_sec=10.0)
    cb.record_failure(0.0)
    cb.record_failure(1.0)
    blocked_while_open = not cb.allow_request(5.0)
    probe_allowed = cb.allow_request(12.0)
    cb.record_success()

    core = {
        "token_bucket": {
            "capacity": 5.0,
            "burst_allowed_of_8": allowed_burst,
            "refill_after_1s_allowed": bool(allowed_after_refill),
        },
        "circuit_breaker": {
            "blocked_while_open": blocked_while_open,
            "half_open_probe_allowed": probe_allowed,
            "recovered_state": cb.state,
        },
        "raft_quorum": analyze_raft_quorum(cluster_size),
    }
    canonical = json.dumps(core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {**core, "attestation_sha256": hashlib.sha256(canonical).hexdigest()}
