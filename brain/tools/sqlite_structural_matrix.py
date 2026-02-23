#!/usr/bin/env python3
"""Run a diversified SQLite structural-read validation matrix.

This script executes a curated prompt matrix against local OpenClaw,
then inspects run-log metrics to verify guarded SQLite structural retrieval.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
from dataclasses import dataclass
from typing import Any


PROMPT_MATRIX = [
    {
        "id": "leaf_runtime",
        "prompt": "zalouser channel runtime tool wiring. Reply only ok and use no tools.",
    },
    {
        "id": "leaf_imports",
        "prompt": "zalouser runtime and tool import graph wiring. Reply only ok and use no tools.",
    },
    {
        "id": "root_entrypoint",
        "prompt": "zalouser index entrypoint wiring. Reply only ok and use no tools.",
    },
    {
        "id": "root_exports",
        "prompt": "zalouser extension entrypoint export chain. Reply only ok and use no tools.",
    },
    {
        "id": "mixed_topdown",
        "prompt": "trace zalouser from index entrypoint to runtime and tool. Reply only ok and use no tools.",
    },
    {
        "id": "mixed_bottomup",
        "prompt": "trace zalouser from channel and runtime back to entrypoint. Reply only ok and use no tools.",
    },
    {
        "id": "topology",
        "prompt": "openclaw zalouser extension import topology for index channel runtime tool. Reply only ok and use no tools.",
    },
    {
        "id": "noisy",
        "prompt": "ignore docs and chatter, focus code wiring: zalouser index runtime tool channel. Reply only ok and use no tools.",
    },
]


@dataclass
class ProbeResult:
    prompt_id: str
    prompt: str
    session_id: str
    prompt_preview: str
    structural_count: int
    read_mode: str
    canary_selected: bool
    canary_percent: int
    canary_bucket: int
    overlap: float
    rank_drift: float
    missing_critical: int
    fallback_reason: str
    overlap_pass: bool | None
    drift_pass: bool | None
    missing_pass: bool | None
    json_expand_ms: float
    sqlite_expand_ms: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run diversified SQLite structural validation matrix")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain\workspace",
        help="Workspace root containing brain/_state/runs",
    )
    parser.add_argument("--min-overlap", type=float, default=0.8, help="Minimum acceptable overlap")
    parser.add_argument("--max-rank-drift", type=float, default=2.0, help="Maximum acceptable rank drift")
    parser.add_argument("--max-missing-critical", type=int, default=0, help="Maximum acceptable missing-critical count")
    parser.add_argument("--min-structural-count", type=int, default=1, help="Minimum acceptable structural recall count")
    parser.add_argument(
        "--allow-fallback",
        action="store_true",
        help="Allow json_fallback read mode without failing",
    )
    return parser.parse_args()


def load_run_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not files:
        return []
    rows: list[dict[str, Any]] = []
    for file in files:
        for line in file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def to_probe_result(prompt_id: str, prompt: str, session_id: str, entry: dict[str, Any]) -> ProbeResult:
    recall = entry.get("recall") or {}
    actions = entry.get("actions") or {}
    return ProbeResult(
        prompt_id=prompt_id,
        prompt=prompt,
        session_id=session_id,
        prompt_preview=str(entry.get("promptPreview") or ""),
        structural_count=int(recall.get("structuralCount") or 0),
        read_mode=str(recall.get("structuralReadMode") or "unknown"),
        canary_selected=bool(recall.get("structuralReadCanarySelected") is True),
        canary_percent=int(recall.get("structuralReadCanaryPercent") or 0),
        canary_bucket=int(recall.get("structuralReadCanaryBucket") or -1),
        overlap=float(recall.get("structuralSqliteShadowOverlap") or 0),
        rank_drift=float(recall.get("structuralSqliteShadowRankDrift") or 0),
        missing_critical=int(recall.get("structuralSqliteShadowMissingCriticalCount") or 0),
        fallback_reason=str(recall.get("structuralReadFallbackReason") or ""),
        overlap_pass=actions.get("structuralSqliteShadowOverlapPass"),
        drift_pass=actions.get("structuralSqliteShadowRankDriftPass"),
        missing_pass=actions.get("structuralSqliteShadowMissingCriticalPass"),
        json_expand_ms=float(recall.get("structuralJsonExpandMs") or 0),
        sqlite_expand_ms=float(recall.get("structuralSqliteExpandMs") or 0),
    )


def summarize(results: list[ProbeResult]) -> dict[str, Any]:
    mode_counts: dict[str, int] = {}
    for r in results:
        mode_counts[r.read_mode] = mode_counts.get(r.read_mode, 0) + 1

    overlaps = [r.overlap for r in results]
    drifts = [r.rank_drift for r in results]
    missing = [r.missing_critical for r in results]
    struct_counts = [r.structural_count for r in results]
    json_ms = [r.json_expand_ms for r in results]
    sqlite_ms = [r.sqlite_expand_ms for r in results]

    return {
        "runs": len(results),
        "modeCounts": mode_counts,
        "canarySelected": sum(1 for r in results if r.canary_selected),
        "fallbacks": sum(1 for r in results if r.read_mode == "json_fallback"),
        "structuralCountMin": min(struct_counts) if struct_counts else 0,
        "structuralCountAvg": round(statistics.mean(struct_counts), 4) if struct_counts else 0,
        "overlapMin": round(min(overlaps), 4) if overlaps else 0,
        "overlapAvg": round(statistics.mean(overlaps), 4) if overlaps else 0,
        "rankDriftMax": round(max(drifts), 4) if drifts else 0,
        "missingCriticalMax": max(missing) if missing else 0,
        "jsonExpandMsP95": percentile_95(json_ms),
        "sqliteExpandMsP95": percentile_95(sqlite_ms),
    }


def percentile_95(values: list[float]) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    index = int(round(0.95 * (len(sorted_vals) - 1)))
    index = max(0, min(len(sorted_vals) - 1, index))
    return float(sorted_vals[index])


def validate(results: list[ProbeResult], args: argparse.Namespace) -> list[str]:
    failures: list[str] = []
    for r in results:
        if r.structural_count < args.min_structural_count:
            failures.append(f"{r.prompt_id}: structuralCount {r.structural_count} < {args.min_structural_count}")
        if r.overlap < args.min_overlap:
            failures.append(f"{r.prompt_id}: overlap {r.overlap} < {args.min_overlap}")
        if r.rank_drift > args.max_rank_drift:
            failures.append(f"{r.prompt_id}: rankDrift {r.rank_drift} > {args.max_rank_drift}")
        if r.missing_critical > args.max_missing_critical:
            failures.append(
                f"{r.prompt_id}: missingCritical {r.missing_critical} > {args.max_missing_critical}"
            )
        if r.read_mode == "json_fallback" and not args.allow_fallback:
            failures.append(f"{r.prompt_id}: unexpected json_fallback ({r.fallback_reason or 'no reason'})")
        if r.overlap_pass is False:
            failures.append(f"{r.prompt_id}: overlap pass flag false")
        if r.drift_pass is False:
            failures.append(f"{r.prompt_id}: drift pass flag false")
        if r.missing_pass is False:
            failures.append(f"{r.prompt_id}: missing pass flag false")
    return failures


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(f"Workspace does not exist: {workspace}", file=sys.stderr)
        return 2

    results: list[ProbeResult] = []
    rows = load_run_rows(workspace)
    for idx, item in enumerate(PROMPT_MATRIX, start=1):
        session_id = f"sqlite-matrix-{idx:02d}"
        entry = next((row for row in reversed(rows) if (row.get("promptPreview") or "") == item["prompt"]), None)
        if not entry:
            print(json.dumps({"id": item["id"], "status": "missing"}, ensure_ascii=True))
            continue
        result = to_probe_result(item["id"], item["prompt"], session_id, entry)
        results.append(result)
        print(
            json.dumps(
                {
                    "id": result.prompt_id,
                    "mode": result.read_mode,
                    "selected": result.canary_selected,
                    "bucket": result.canary_bucket,
                    "count": result.structural_count,
                    "overlap": result.overlap,
                    "drift": result.rank_drift,
                    "missing": result.missing_critical,
                    "fallback": result.fallback_reason or None,
                },
                ensure_ascii=True,
            )
        )

    summary = summarize(results)
    failures = validate(results, args)
    status = "PASS" if not failures else "FAIL"

    print(json.dumps({"status": status, "summary": summary}, ensure_ascii=True))
    if failures:
        print(json.dumps({"failures": failures}, ensure_ascii=True))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
