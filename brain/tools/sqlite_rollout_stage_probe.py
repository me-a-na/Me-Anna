#!/usr/bin/env python3
"""Probe latest run-log rows for SQLite rollout matrix prompts (substring match)."""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
from typing import Any

PROMPTS = [
    ("leaf_runtime", "zalouser channel runtime tool wiring. Reply only ok and use no tools."),
    ("leaf_imports", "zalouser runtime and tool import graph wiring. Reply only ok and use no tools."),
    ("root_entrypoint", "zalouser index entrypoint wiring. Reply only ok and use no tools."),
    ("root_exports", "zalouser extension entrypoint export chain. Reply only ok and use no tools."),
    ("mixed_topdown", "trace zalouser from index entrypoint to runtime and tool. Reply only ok and use no tools."),
    ("mixed_bottomup", "trace zalouser from channel and runtime back to entrypoint. Reply only ok and use no tools."),
    ("topology", "openclaw zalouser extension import topology for index channel runtime tool. Reply only ok and use no tools."),
    ("noisy", "ignore docs and chatter, focus code wiring: zalouser index runtime tool channel. Reply only ok and use no tools."),
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="SQLite rollout stage probe")
    p.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace", help="Workspace root")
    p.add_argument("--expect-continuity-percent", type=int, default=-1, help="Expected continuity canary percent")
    p.add_argument("--allow-continuity-json-primary", action="store_true", help="Allow continuity mode json_primary")
    p.add_argument("--expect-structural-percent", type=int, default=-1, help="Expected structural canary percent")
    return p.parse_args()


def load_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows: list[dict[str, Any]] = []
    for f in sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    rows = load_rows(workspace)
    failures: list[str] = []
    probe_rows: list[dict[str, Any]] = []

    for prompt_id, prompt in PROMPTS:
        row = next((r for r in reversed(rows) if prompt in str(r.get("promptPreview") or "")), None)
        if row is None:
            failures.append(f"{prompt_id}: missing latest row")
            print(json.dumps({"id": prompt_id, "status": "missing"}, ensure_ascii=True))
            continue
        actions = row.get("actions") or {}
        recall = row.get("recall") or {}
        item = {
            "id": prompt_id,
            "at": row.get("at"),
            "continuityMode": actions.get("continuityReadMode"),
            "continuitySelected": bool(actions.get("continuityReadCanarySelected") is True),
            "continuityPercent": as_int(actions.get("continuityReadCanaryPercent"), 0),
            "continuityBucket": as_int(actions.get("continuityReadCanaryBucket"), -1),
            "continuityOverlap": as_float(actions.get("continuitySqliteShadowOverlap"), 0.0),
            "continuityDrift": as_int(actions.get("continuitySqliteShadowRunCountDrift"), 0),
            "continuityMissing": as_int(actions.get("continuitySqliteShadowMissingCriticalCount"), 0),
            "structuralMode": recall.get("structuralReadMode"),
            "structuralSelected": bool(recall.get("structuralReadCanarySelected") is True),
            "structuralPercent": as_int(recall.get("structuralReadCanaryPercent"), 0),
            "structuralBucket": as_int(recall.get("structuralReadCanaryBucket"), -1),
            "structuralOverlap": as_float(recall.get("structuralSqliteShadowOverlap"), 0.0),
            "structuralDrift": as_float(recall.get("structuralSqliteShadowRankDrift"), 0.0),
            "structuralMissing": as_int(recall.get("structuralSqliteShadowMissingCriticalCount"), 0),
        }
        probe_rows.append(item)
        print(
            json.dumps(
                {
                    "id": prompt_id,
                    "continuity": {
                        "mode": item["continuityMode"],
                        "selected": item["continuitySelected"],
                        "percent": item["continuityPercent"],
                        "bucket": item["continuityBucket"],
                    },
                    "structural": {
                        "mode": item["structuralMode"],
                        "selected": item["structuralSelected"],
                        "percent": item["structuralPercent"],
                        "bucket": item["structuralBucket"],
                    },
                },
                ensure_ascii=True,
            )
        )

    if probe_rows:
        cont_percents = [r["continuityPercent"] for r in probe_rows]
        struct_percents = [r["structuralPercent"] for r in probe_rows]
        summary = {
            "runs": len(probe_rows),
            "continuity": {
                "modeCounts": {
                    k: sum(1 for r in probe_rows if r["continuityMode"] == k)
                    for k in sorted({r["continuityMode"] for r in probe_rows})
                },
                "selectedCount": sum(1 for r in probe_rows if r["continuitySelected"]),
                "percentMin": min(cont_percents),
                "percentMax": max(cont_percents),
                "overlapMin": min(r["continuityOverlap"] for r in probe_rows),
                "driftMax": max(r["continuityDrift"] for r in probe_rows),
                "missingMax": max(r["continuityMissing"] for r in probe_rows),
            },
            "structural": {
                "modeCounts": {
                    k: sum(1 for r in probe_rows if r["structuralMode"] == k)
                    for k in sorted({r["structuralMode"] for r in probe_rows})
                },
                "selectedCount": sum(1 for r in probe_rows if r["structuralSelected"]),
                "percentMin": min(struct_percents),
                "percentMax": max(struct_percents),
                "overlapMin": min(r["structuralOverlap"] for r in probe_rows),
                "driftMax": max(r["structuralDrift"] for r in probe_rows),
                "missingMax": max(r["structuralMissing"] for r in probe_rows),
            },
        }
    else:
        summary = {"runs": 0}

    if args.expect_continuity_percent >= 0:
        for r in probe_rows:
            if r["continuityPercent"] != args.expect_continuity_percent:
                failures.append(
                    f"{r['id']}: continuityPercent {r['continuityPercent']} != {args.expect_continuity_percent}"
                )

    if args.expect_structural_percent >= 0:
        for r in probe_rows:
            if r["structuralPercent"] != args.expect_structural_percent:
                failures.append(
                    f"{r['id']}: structuralPercent {r['structuralPercent']} != {args.expect_structural_percent}"
                )

    if not args.allow_continuity_json_primary:
        for r in probe_rows:
            if r["continuityMode"] == "json_primary":
                failures.append(f"{r['id']}: continuityMode json_primary")

    status = "PASS" if not failures else "FAIL"
    print(json.dumps({"status": status, "summary": summary}, ensure_ascii=True))
    if failures:
        print(json.dumps({"failures": failures}, ensure_ascii=True))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
