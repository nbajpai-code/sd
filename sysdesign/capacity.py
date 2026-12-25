"""Zero-dependency Distributed Systems Capacity, SLO & Consistent Hashing Engine.

Python 3.9+ stdlib only:
- Back-of-the-envelope QPS, peak burst, network bandwidth, and storage sizing
- Little's Law concurrency estimator
- Composite serial/parallel availability & monthly SLO error-budget calculator
- Virtual-node Consistent Hashing ring with partition distribution skew analysis
"""

from __future__ import annotations

import bisect
import hashlib
from typing import Any, Dict, List, Sequence, Tuple


def estimate_capacity(
    daily_active_users: int,
    requests_per_user_per_day: float = 20.0,
    peak_to_avg_ratio: float = 3.0,
    avg_payload_kb: float = 4.0,
    avg_latency_ms: float = 50.0,
    retention_days: int = 365,
    replication_factor: int = 3,
) -> Dict[str, Any]:
    """Compute QPS, concurrency (Little's Law), egress bandwidth, and storage footprint."""
    if daily_active_users < 1 or requests_per_user_per_day <= 0:
        raise ValueError("daily_active_users and requests_per_user_per_day must be positive")
    if peak_to_avg_ratio < 1.0 or replication_factor < 1:
        raise ValueError("peak_to_avg_ratio and replication_factor must be >= 1")

    total_daily_requests = daily_active_users * requests_per_user_per_day
    avg_qps = total_daily_requests / 86_400.0
    peak_qps = avg_qps * peak_to_avg_ratio
    # Little's Law: L = lambda * W
    peak_concurrency = peak_qps * (avg_latency_ms / 1000.0)
    peak_bandwidth_mbps = (peak_qps * avg_payload_kb * 8.0) / 1000.0
    daily_storage_gb = (total_daily_requests * avg_payload_kb * replication_factor) / (1024.0 * 1024.0)
    total_storage_tb = (daily_storage_gb * retention_days) / 1024.0

    return {
        "daily_active_users": daily_active_users,
        "total_daily_requests": int(round(total_daily_requests)),
        "avg_qps": round(avg_qps, 2),
        "peak_qps": round(peak_qps, 2),
        "peak_concurrency_littles_law": round(peak_concurrency, 2),
        "peak_bandwidth_mbps": round(peak_bandwidth_mbps, 2),
        "daily_replicated_storage_gb": round(daily_storage_gb, 3),
        "retention_storage_tb": round(total_storage_tb, 3),
    }


def composite_availability(
    serial_slos: Sequence[float],
    parallel_replica_slo: float | None = None,
    parallel_replicas: int = 1,
) -> Dict[str, Any]:
    """Calculate end-to-end availability and monthly (30d) error budget in minutes."""
    if not serial_slos:
        raise ValueError("serial_slos must not be empty")
    for s in serial_slos:
        if not (0.0 < s <= 1.0):
            raise ValueError(f"SLO {s} must be in (0.0, 1.0]")

    avail = 1.0
    for s in serial_slos:
        avail *= s
    if parallel_replica_slo is not None:
        if not (0.0 < parallel_replica_slo <= 1.0) or parallel_replicas < 1:
            raise ValueError("Invalid parallel replica parameters")
        avail *= 1.0 - ((1.0 - parallel_replica_slo) ** parallel_replicas)

    monthly_minutes = 30.0 * 24.0 * 60.0
    error_budget_minutes = monthly_minutes * (1.0 - avail)
    return {
        "effective_availability": round(avail, 8),
        "effective_nines_percent": round(avail * 100.0, 6),
        "monthly_error_budget_minutes": round(error_budget_minutes, 3),
    }


class ConsistentHashRing:
    """SHA-256 Consistent Hash Ring with configurable virtual nodes per shard."""

    def __init__(self, nodes: Sequence[str], virtual_nodes: int = 64) -> None:
        if not nodes or virtual_nodes < 1:
            raise ValueError("nodes must be non-empty and virtual_nodes >= 1")
        self.virtual_nodes = virtual_nodes
        self._ring: List[Tuple[int, str]] = []
        self._nodes: List[str] = []
        for node in nodes:
            self.add_node(node)

    @staticmethod
    def _hash(key: str) -> int:
        return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)

    def add_node(self, node: str) -> None:
        if node in self._nodes:
            return
        self._nodes.append(node)
        for v in range(self.virtual_nodes):
            h = self._hash(f"{node}#vn{v}")
            bisect.insort(self._ring, (h, node))

    def remove_node(self, node: str) -> None:
        if node not in self._nodes:
            return
        self._nodes.remove(node)
        self._ring = [(h, n) for h, n in self._ring if n != node]

    def get_node(self, key: str) -> str:
        if not self._ring:
            raise RuntimeError("Hash ring has no active nodes")
        h = self._hash(key)
        idx = bisect.bisect_left(self._ring, (h, ""))
        if idx == len(self._ring):
            idx = 0
        return self._ring[idx][1]

    def distribution_report(self, num_keys: int = 2000) -> Dict[str, Any]:
        counts: Dict[str, int] = {n: 0 for n in self._nodes}
        for i in range(num_keys):
            owner = self.get_node(f"key:{i}")
            counts[owner] += 1
        avg = num_keys / len(self._nodes)
        max_load = max(counts.values())
        min_load = min(counts.values())
        return {
            "num_nodes": len(self._nodes),
            "virtual_nodes": self.virtual_nodes,
            "num_keys": num_keys,
            "counts": counts,
            "skew_ratio": round(max_load / avg, 3),
            "min_load": min_load,
            "max_load": max_load,
        }
