"""Command-line interface for sysdesign (capacity, consistent hashing & resilience audit)."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from sysdesign import __version__
from sysdesign.capacity import (
    ConsistentHashRing,
    composite_availability,
    estimate_capacity,
)
from sysdesign.resilience import run_resilience_audit


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sysdesign-cli",
        description="Distributed Systems Capacity, Consistent Hashing & Resilience Simulator",
    )
    parser.add_argument("--version", action="version", version=f"sysdesign-cli {__version__}")

    sub = parser.add_subparsers(dest="command")

    cap_p = sub.add_parser("capacity", help="Run QPS, bandwidth, storage & SLO budget estimation")
    cap_p.add_argument("--dau", type=int, default=1_000_000)
    cap_p.add_argument("--req-per-user", type=float, default=20.0)

    ring_p = sub.add_parser("hash-ring", help="Simulate Consistent Hash Ring shard distribution")
    ring_p.add_argument("--nodes", type=int, default=4)
    ring_p.add_argument("--vnodes", type=int, default=128)
    ring_p.add_argument("--keys", type=int, default=2000)

    res_p = sub.add_parser("resilience-audit", help="Run token bucket, circuit breaker & Raft quorum audit")
    res_p.add_argument("--cluster-size", type=int, default=5)

    args = parser.parse_args(argv)
    if args.command == "capacity":
        result = {
            "capacity": estimate_capacity(args.dau, requests_per_user_per_day=args.req_per_user),
            "slo": composite_availability([0.9995, 0.9999], parallel_replica_slo=0.995, parallel_replicas=3),
        }
    elif args.command == "hash-ring":
        nodes = [f"shard-{i + 1}" for i in range(args.nodes)]
        result = ConsistentHashRing(nodes, virtual_nodes=args.vnodes).distribution_report(num_keys=args.keys)
    elif args.command == "resilience-audit":
        result = run_resilience_audit(cluster_size=args.cluster_size)
    else:
        parser.print_help()
        return 0

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
