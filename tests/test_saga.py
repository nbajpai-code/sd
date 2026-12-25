"""Unit tests for sysdesign.saga."""

import pytest

from sysdesign.saga import SagaStep, analyze_saga


def test_analyze_saga_computes_success_and_weakest_step() -> None:
    steps = [
        SagaStep("reserve-inventory", 20.0, 15.0, 0.01),
        SagaStep("charge-payment", 80.0, 40.0, 0.05),
        SagaStep("schedule-shipping", 30.0, 20.0, 0.02),
    ]
    res = analyze_saga(steps, outbox_poll_overhead_ms=5.0)
    assert res.step_count == 3
    assert res.weakest_step == "charge-payment"
    assert abs(res.end_to_end_success_prob - (0.99 * 0.95 * 0.98)) < 1e-4
    assert res.happy_path_latency_ms == 145.0


def test_analyze_saga_validation() -> None:
    with pytest.raises(ValueError):
        analyze_saga([])
    with pytest.raises(ValueError):
        analyze_saga([SagaStep("x", 10.0, 5.0, 1.5)])
