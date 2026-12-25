"""NodeFleet command line: plan placements, inventory the fleet, plan transfers, fetch sources."""
from __future__ import annotations

import argparse
import json
import sys

from .bridge import Job, Node, inventory, plan_fleet, plan_transfer
from .core import run as fetch_run


def _load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _emit(obj: dict, out: str) -> None:
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if out == "-":
        print(text)
    else:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nodefleet",
        description="Bridge a cloud agent to your local PC, servers and cloud VMs: "
                    "inventory the fleet, plan where jobs run, plan data transfers, fetch sources.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("inventory", help="summarise fleet capacity from a fleet JSON file")
    p.add_argument("fleet")
    p.add_argument("--out", default="-")

    p = sub.add_parser("plan", help="place jobs onto nodes (proposal only, nothing executes)")
    p.add_argument("fleet", help="JSON with 'nodes' and 'jobs'")
    p.add_argument("--out", default="-")

    p = sub.add_parser("transfer", help="plan a chunked, resumable, verifiable transfer")
    p.add_argument("--bytes", type=int, required=True, dest="size_bytes")
    p.add_argument("--chunk-mb", type=float, default=38)
    p.add_argument("--rate-mbps", type=float, default=32)
    p.add_argument("--source", default="")
    p.add_argument("--target", default="")
    p.add_argument("--out", default="-")

    p = sub.add_parser("fetch", help="fetch L0/L1/L2 sources, dedup incrementally, emit unified JSON")
    p.add_argument("config")
    p.add_argument("--db", default="state.sqlite3")
    p.add_argument("--out", default="-")

    args = parser.parse_args(argv)
    if args.command == "inventory":
        nodes = [Node.from_dict(n) for n in _load(args.fleet).get("nodes", [])]
        _emit(inventory(nodes), args.out)
    elif args.command == "plan":
        cfg = _load(args.fleet)
        nodes = [Node.from_dict(n) for n in cfg.get("nodes", [])]
        jobs = [Job.from_dict(j) for j in cfg.get("jobs", [])]
        _emit(plan_fleet(nodes, jobs), args.out)
    elif args.command == "transfer":
        _emit(plan_transfer(args.size_bytes, args.chunk_mb, args.rate_mbps,
                            args.source, args.target), args.out)
    elif args.command == "fetch":
        _emit(fetch_run(_load(args.config), args.db), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
