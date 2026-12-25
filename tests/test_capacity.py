"""Tests for Distributed Systems capacity, SLO, and consistent hashing."""

from __future__ import annotations

import pytest

from sysdesign.capacity import (
    ConsistentHashRing,
    composite_availability,
    estimate_capacity,
)


def test_capacity_estimation_and_littles_law() -> None:
    report = estimate_capacity(
        daily_active_users=1_000_000,
        requests_per_user_per_day=24.0,
        peak_to_avg_ratio=3.0,
        avg_payload_kb=4.0,
        avg_latency_ms=50.0,
    )
    assert report["total_daily_requests"] == 24_000_000
    assert report["peak_qps"] > report["avg_qps"]
    assert report["peak_concurrency_littles_law"] > 0
    assert report["retention_storage_tb"] > 0


def test_composite_availability_and_error_budget() -> None:
    serial = composite_availability([0.999, 0.999])
    assert serial["effective_availability"] < 0.999
    assert serial["monthly_error_budget_minutes"] > 80.0

    replicated = composite_availability([0.9999], parallel_replica_slo=0.99, parallel_replicas=3)
    assert replicated["effective_availability"] > 0.9998


def test_consistent_hash_ring_balance_and_minimal_rebalance() -> None:
    ring = ConsistentHashRing(["shard-a", "shard-b", "shard-c", "shard-d"], virtual_nodes=128)
    dist = ring.distribution_report(num_keys=2000)
    assert sum(dist["counts"].values()) == 2000
    assert dist["skew_ratio"] < 1.35

    before = {f"k{i}": ring.get_node(f"k{i}") for i in range(500)}
    ring.add_node("shard-e")
    moved = sum(1 for k, old in before.items() if ring.get_node(k) != old)
    # Ideally ~1/5 of keys move (~100), far below modulo rehash (~400)
    assert 40 <= moved <= 180

    with pytest.raises(ValueError):
        ConsistentHashRing([])
