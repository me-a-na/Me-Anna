#!/usr/bin/env python3
"""Bounded maintenance sweep/report for lifecycle JSONL retention."""

from __future__ import annotations

import argparse
import json
import pathlib

import me_anna_jsonl_retention


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lifecycle JSONL retention maintenance")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--report-only", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    lifecycle_root = workspace / "brain" / "_state" / "lifecycle"
    me_anna_jsonl_retention.ensure_default_policy_file(workspace)
    before = me_anna_jsonl_retention.largest_hot_files(lifecycle_root, limit=max(1, int(args.limit or 1)))
    sweep = {
        "status": "SKIP",
        "reason": "report_only",
        "rotatedCount": 0,
        "prunedCount": 0,
    }
    if not args.report_only:
        sweep = me_anna_jsonl_retention.sweep_directory(lifecycle_root)
    after = me_anna_jsonl_retention.largest_hot_files(lifecycle_root, limit=max(1, int(args.limit or 1)))
    payload = {
        "status": "PASS",
        "workspace": str(workspace),
        "lifecycleRoot": str(lifecycle_root),
        "before": before,
        "sweep": sweep,
        "after": after,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
