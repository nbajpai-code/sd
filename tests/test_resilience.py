"""Tests for Distributed Systems resilience simulator (TokenBucket, CircuitBreaker, Raft)."""

from __future__ import annotations

import pytest

from sysdesign.resilience import (
    CircuitBreaker,
    TokenBucket,
    analyze_raft_quorum,
    run_resilience_audit,
)


def test_token_bucket_burst_and_refill() -> None:
    tb = TokenBucket(capacity=3.0, refill_rate_per_sec=1.0)
    assert [tb.allow(0.0) for _ in range(4)] == [True, True, True, False]
    assert tb.allow(1.0) is True
    assert tb.allow(1.0) is False


def test_circuit_breaker_lifecycle() -> None:
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_sec=15.0)
    cb.record_failure(0.0)
    assert cb.state == "CLOSED"
    cb.record_failure(1.0)
    assert cb.state == "OPEN"
    assert cb.allow_request(10.0) is False
    assert cb.allow_request(16.0) is True
    assert cb.state == "HALF_OPEN"
    cb.record_success()
    assert cb.state == "CLOSED"


def test_raft_quorum_and_audit_attestation() -> None:
    q5 = analyze_raft_quorum(5)
    assert q5["quorum_required"] == 3
    assert q5["max_node_failures_tolerated"] == 2
    assert q5["even_size_split_brain_inefficiency"] is False

    q4 = analyze_raft_quorum(4)
    assert q4["even_size_split_brain_inefficiency"] is True

    audit1 = run_resilience_audit(5)
    audit2 = run_resilience_audit(5)
    assert audit1["attestation_sha256"] == audit2["attestation_sha256"]
    assert len(audit1["attestation_sha256"]) == 64

    with pytest.raises(ValueError):
        analyze_raft_quorum(0)
