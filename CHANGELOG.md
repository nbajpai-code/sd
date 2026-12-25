# Changelog

All notable changes to this project are documented in this file.

## [1.1.0] - 2026-12-25

### Added
- **LRU/LFU/FIFO Cache Eviction & EMAT Latency Simulator (`sysdesign/cache_sim.py`, #8, #11):** Exact trace simulation across LRU, LFU, and FIFO policies with hit ratio, evictions, and effective memory access time.
- **Distributed Saga Compensation & Outbox Latency Estimator (`sysdesign/saga.py`, #9, #12):** Computes end-to-end saga success probability, rollback overhead, expected latency, and weakest step.

## [1.0.0] - 2026-12-25

### Added
- **Capacity, SLO & Consistent Hashing Engine** (`sysdesign/capacity.py`): QPS/bandwidth/storage sizer, Little's Law concurrency, composite serial/parallel availability & monthly SLO error-budget calculator, and SHA-256 virtual-node `ConsistentHashRing`.
- **Resilience Simulator** (`sysdesign/resilience.py`): deterministic `TokenBucket` rate limiter, three-state `CircuitBreaker`, Raft quorum fault-tolerance analyzer, and SHA-256 attested resilience audit.
- **Packaged CLI** (`sysdesign-cli` via `pyproject.toml` and `sysdesign/cli.py`): `--version`, `capacity`, `hash-ring`, and `resilience-audit` commands.
- **CI & Automated Release Pipeline** (`.github/workflows/ci.yml`, `.github/workflows/release.yml`): Node JS syntax checks + Ruff, Bandit, pytest, wheel/sdist build, clean install smoke test, `SHA256SUMS.txt`, and GitHub Release publishing.
- **Security Policy** (`SECURITY.md`).

### Removed
- Removed unused default `npm-publish.yml` template workflow (repository does not publish an npm package).
