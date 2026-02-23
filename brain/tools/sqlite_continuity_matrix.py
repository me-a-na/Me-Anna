#!/usr/bin/env python3
"""Run a diversified SQLite continuity-read validation matrix.

This script inspects run-log continuity metrics and validates guarded
SQLite continuity canary behavior.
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
    injected_lines: int
    run_count: int
    read_mode: str
    canary_selected: bool
    canary_percent: int
    canary_bucket: int
    overlap: float
    run_count_drift: int
    missing_critical: int
    json_lines: int
    sqlite_lines: int
    fallback_reason: str
    overlap_pass: bool | None
    run_drift_pass: bool | None
    missing_pass: bool | None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run diversified SQLite continuity validation matrix")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain\workspace",
        help="Workspace root containing brain/_state/runs",
    )
    parser.add_argument("--min-overlap", type=float, default=1.0, help="Minimum acceptable continuity overlap")
    parser.add_argument("--max-run-drift", type=int, default=0, help="Maximum acceptable continuity runCount drift")
    parser.add_argument(
        "--max-missing-critical", type=int, default=0, help="Maximum acceptable missing-critical continuity lines"
    )
    parser.add_argument("--min-injected-lines", type=int, default=0, help="Minimum acceptable continuity injected line count")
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
    actions = entry.get("actions") or {}
    return ProbeResult(
        prompt_id=prompt_id,
        prompt=prompt,
        session_id=session_id,
        prompt_preview=str(entry.get("promptPreview") or ""),
        injected_lines=int(actions.get("continuityInjectedLineCount") or 0),
        run_count=int(actions.get("continuityRunCount") or 0),
        read_mode=str(actions.get("continuityReadMode") or "unknown"),
        canary_selected=bool(actions.get("continuityReadCanarySelected") is True),
        canary_percent=int(actions.get("continuityReadCanaryPercent") or 0),
        canary_bucket=int(actions.get("continuityReadCanaryBucket") or -1),
        overlap=float(actions.get("continuitySqliteShadowOverlap") or 0),
        run_count_drift=int(actions.get("continuitySqliteShadowRunCountDrift") or 0),
        missing_critical=int(actions.get("continuitySqliteShadowMissingCriticalCount") or 0),
        json_lines=int(actions.get("continuitySqliteShadowJsonLineCount") or 0),
        sqlite_lines=int(actions.get("continuitySqliteShadowSqliteLineCount") or 0),
        fallback_reason=str(actions.get("continuityReadFallbackReason") or ""),
        overlap_pass=actions.get("continuitySqliteShadowOverlapPass"),
        run_drift_pass=actions.get("continuitySqliteShadowRunCountDriftPass"),
        missing_pass=actions.get("continuitySqliteShadowMissingCriticalPass"),
    )


def summarize(results: list[ProbeResult]) -> dict[str, Any]:
    mode_counts: dict[str, int] = {}
    for r in results:
        mode_counts[r.read_mode] = mode_counts.get(r.read_mode, 0) + 1

    overlaps = [r.overlap for r in results]
    run_drifts = [r.run_count_drift for r in results]
    missing = [r.missing_critical for r in results]
    injected = [r.injected_lines for r in results]

    return {
        "runs": len(results),
        "modeCounts": mode_counts,
        "canarySelected": sum(1 for r in results if r.canary_selected),
        "fallbacks": sum(1 for r in results if r.read_mode == "json_fallback"),
        "injectedLineMin": min(injected) if injected else 0,
        "injectedLineAvg": round(statistics.mean(injected), 4) if injected else 0,
        "overlapMin": round(min(overlaps), 4) if overlaps else 0,
        "overlapAvg": round(statistics.mean(overlaps), 4) if overlaps else 0,
        "runCountDriftMax": max(run_drifts) if run_drifts else 0,
        "missingCriticalMax": max(missing) if missing else 0,
    }


def validate(results: list[ProbeResult], args: argparse.Namespace) -> list[str]:
    failures: list[str] = []
    for r in results:
        if r.injected_lines < args.min_injected_lines:
            failures.append(f"{r.prompt_id}: injectedLines {r.injected_lines} < {args.min_injected_lines}")
        if r.overlap < args.min_overlap:
            failures.append(f"{r.prompt_id}: overlap {r.overlap} < {args.min_overlap}")
        if r.run_count_drift > args.max_run_drift:
            failures.append(f"{r.prompt_id}: runCountDrift {r.run_count_drift} > {args.max_run_drift}")
        if r.missing_critical > args.max_missing_critical:
            failures.append(f"{r.prompt_id}: missingCritical {r.missing_critical} > {args.max_missing_critical}")
        if r.read_mode == "json_fallback" and not args.allow_fallback:
            failures.append(f"{r.prompt_id}: unexpected json_fallback ({r.fallback_reason or 'no reason'})")
        if r.overlap_pass is False:
            failures.append(f"{r.prompt_id}: overlap pass flag false")
        if r.run_drift_pass is False:
            failures.append(f"{r.prompt_id}: run-drift pass flag false")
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
        session_id = f"sqlite-continuity-matrix-{idx:02d}"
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
                    "lines": result.injected_lines,
                    "overlap": result.overlap,
                    "runDrift": result.run_count_drift,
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
