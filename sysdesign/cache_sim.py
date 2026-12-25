"""Exact LRU, LFU, and FIFO cache eviction trace simulator and effective access latency model."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import asdict, dataclass
from typing import Dict, Sequence


@dataclass(frozen=True)
class CacheSimulationResult:
    """Hit/miss statistics and effective average access time (EMAT) for a cache policy."""

    policy: str
    capacity: int
    total_requests: int
    hits: int
    misses: int
    evictions: int
    hit_ratio: float
    effective_latency_ms: float

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def simulate_cache(
    trace: Sequence[str],
    capacity: int,
    policy: str = "LRU",
    hit_latency_ms: float = 0.5,
    miss_latency_ms: float = 25.0,
) -> CacheSimulationResult:
    """Simulate LRU, FIFO, or LFU cache eviction over a key access trace."""
    if capacity <= 0:
        raise ValueError("capacity must be positive.")
    pol = policy.strip().upper()
    if pol not in {"LRU", "FIFO", "LFU"}:
        raise ValueError("policy must be 'LRU', 'FIFO', or 'LFU'.")

    hits = misses = evictions = 0

    if pol in {"LRU", "FIFO"}:
        cache: OrderedDict[str, None] = OrderedDict()
        for key in trace:
            if key in cache:
                hits += 1
                if pol == "LRU":
                    cache.move_to_end(key)
            else:
                misses += 1
                if len(cache) >= capacity:
                    cache.popitem(last=False)
                    evictions += 1
                cache[key] = None
    else:
        freqs: Dict[str, int] = {}
        order: OrderedDict[str, None] = OrderedDict()
        for key in trace:
            if key in freqs:
                hits += 1
                freqs[key] += 1
                order.move_to_end(key)
            else:
                misses += 1
                if len(freqs) >= capacity:
                    min_freq = min(freqs.values())
                    victim = next(k for k in order if freqs[k] == min_freq)
                    del freqs[victim]
                    del order[victim]
                    evictions += 1
                freqs[key] = 1
                order[key] = None

    total = len(trace)
    hit_ratio = (hits / total) if total > 0 else 0.0
    emat = hit_ratio * hit_latency_ms + (1.0 - hit_ratio) * miss_latency_ms

    return CacheSimulationResult(
        policy=pol,
        capacity=capacity,
        total_requests=total,
        hits=hits,
        misses=misses,
        evictions=evictions,
        hit_ratio=round(hit_ratio, 4),
        effective_latency_ms=round(emat, 3),
    )
