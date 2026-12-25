"""Unit tests for sysdesign.cache_sim."""

import pytest

from sysdesign.cache_sim import simulate_cache


def test_lru_beats_fifo_on_recency_workload() -> None:
    trace = ["A", "B", "A", "C", "A", "D", "A"]
    lru = simulate_cache(trace, capacity=2, policy="LRU")
    fifo = simulate_cache(trace, capacity=2, policy="FIFO")
    assert lru.hits == 3
    assert lru.hit_ratio > fifo.hit_ratio
    assert lru.effective_latency_ms < fifo.effective_latency_ms


def test_lfu_retains_hot_key() -> None:
    trace = ["hot", "hot", "hot", "cold1", "cold2", "hot"]
    lfu = simulate_cache(trace, capacity=2, policy="LFU")
    assert lfu.hits == 3
    assert lfu.evictions == 1


def test_invalid_cache_params() -> None:
    with pytest.raises(ValueError):
        simulate_cache(["a"], capacity=0)
    with pytest.raises(ValueError):
        simulate_cache(["a"], capacity=2, policy="RANDOM")
