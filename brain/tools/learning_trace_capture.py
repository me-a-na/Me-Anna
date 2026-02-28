#!/usr/bin/env python3
"""Capture learning traces from OpenClaw run logs into structured JSON artifacts."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from learning_common import (
    as_bool,
    as_int,
    as_text,
    classify_task,
    now_iso_utc,
    parse_iso_utc,
    sha1_short,
    write_json,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture learning traces from run logs")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--run-dir", default="brain/_state/runs")
    parser.add_argument("--out-dir", default="brain/_state/learning/traces")
    parser.add_argument("--max-runs", type=int, default=500)
    parser.add_argument("--since", default="", help="Optional ISO UTC lower bound")
    parser.add_argument("--until", default="", help="Optional ISO UTC upper bound")
    return parser.parse_args()


# classify_task imported from learning_common

def infer_tools(actions: dict[str, Any]) -> list[str]:
    tools: set[str] = set()
    if as_int(actions.get("wroteScratchCount"), 0) > 0:
        tools.add("scratch_write")
    if as_int(actions.get("promotionsCount"), 0) > 0:
        tools.add("memory_promote")
    if any(key.startswith("autoTune") for key in actions.keys()):
        tools.add("policy_tuner")
    if any(key.startswith("continuity") for key in actions.keys()):
        tools.add("continuity_guard")
    if any(key.startswith("structural") for key in actions.keys()):
        tools.add("structural_guard")
    if as_bool(actions.get("runLogEnabled")):
        tools.add("run_logging")
    return sorted(tools)


def resolve_fallback_reason(actions: dict[str, Any]) -> str:
    for key in (
        "continuityReadFallbackReason",
        "continuitySqliteReadFallbackReason",
        "structuralReadFallbackReason",
    ):
        value = as_text(actions.get(key)).strip()
        if value:
            return value
    return ""


def is_benign_mirror_parity_fallback(actions: dict[str, Any], fallback_reason: str) -> bool:
    reason_raw = as_text(fallback_reason).strip().lower()
    if not reason_raw:
        return False

    tokens = {part.strip() for part in reason_raw.split(",") if part.strip()}
    if not tokens:
        return False

    allowed_tokens = {"low_overlap", "high_run_count_drift", "missing_critical_lines"}
    if not tokens.issubset(allowed_tokens):
        return False

    read_mode = as_text(actions.get("continuityReadMode")).strip().lower()
    if read_mode != "json_fallback":
        return False

    if as_bool(actions.get("continuityReadForceFallback")):
        return False

    if not as_bool(actions.get("sqliteShadowContinuityParity")):
        return False

    return True


def confidence_for(result: str, non_forced: bool, negative_events: int) -> float:
    score = 0.72
    if result != "success":
        score -= 0.22
    if non_forced:
        score -= 0.15
    if negative_events > 0:
        score -= min(0.25, 0.04 * negative_events)
    return round(max(0.2, min(0.95, score)), 3)


def build_trace(row: dict[str, Any], source_file: str, line_no: int) -> dict[str, Any]:
    at = as_text(row.get("at"))
    session_key = as_text(row.get("sessionKey")) or "unknown"
    prompt = as_text(row.get("promptPreview"))
    actions = row.get("actions") if isinstance(row.get("actions"), dict) else {}
    recall = row.get("recall") if isinstance(row.get("recall"), dict) else {}

    fallback_reason = resolve_fallback_reason(actions)
    benign_fallback = is_benign_mirror_parity_fallback(actions, fallback_reason)
    non_forced_fallback = bool(fallback_reason and "forced_drill" not in fallback_reason and not benign_fallback)
    rollback_triggered = as_bool(actions.get("autoTuneRollbackTriggered"))
    negative_events = as_int(actions.get("autoTuneNegativeEventsThisRun"), 0)

    if rollback_triggered:
        result = "rollback"
    elif non_forced_fallback or negative_events > 0:
        result = "degraded_success"
    else:
        result = "success"

    verifier_refs: list[str] = []
    if non_forced_fallback:
        verifier_refs.append("brain/tools/continuity_stage_gate_report.py")
    if rollback_triggered:
        verifier_refs.append("brain/_state/policy-tuner.json")
    if negative_events > 0:
        verifier_refs.append("brain/_state/policy-tuner-journal.jsonl")

    tool_names = infer_tools(actions)
    trace_id = "trace-" + sha1_short(at, session_key, prompt, source_file, str(line_no), n=14)

    return {
        "traceId": trace_id,
        "capturedAt": now_iso_utc(),
        "source": {
            "runFile": source_file,
            "line": line_no,
        },
        "timestamp": at,
        "sessionKey": session_key,
        "executionContext": as_text(row.get("executionContext") or "interactive"),
        "taskClass": classify_task(prompt),
        "promptPreview": prompt,
        "steps": [
            {"kind": "prompt", "value": prompt[:220]},
            {"kind": "recall", "value": f"recallKeys={len(recall)}"},
            {"kind": "actions", "value": f"actionKeys={len(actions)}"},
        ],
        "tools": {
            "names": tool_names,
            "count": len(tool_names),
        },
        "durationMs": None,
        "result": result,
        "safetyFlags": {
            "fallbackReason": fallback_reason,
            "benignMirrorParityFallback": benign_fallback,
            "nonForcedFallback": non_forced_fallback,
            "rollbackTriggered": rollback_triggered,
            "negativeEvents": negative_events,
        },
        "verifierRefs": verifier_refs,
        "rollbackHandle": "python brain/tools/learning_rollback.py --workspace \"C:\\OpenClaw Brain FastLane\\workspace\" --reason auto-gate-rollback",
        "confidence": confidence_for(result, non_forced_fallback, negative_events),
    }


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    run_dir = (workspace / args.run_dir).resolve() if not Path(args.run_dir).is_absolute() else Path(args.run_dir).resolve()
    out_dir = (workspace / args.out_dir).resolve() if not Path(args.out_dir).is_absolute() else Path(args.out_dir).resolve()

    if not run_dir.exists():
        print(json.dumps({"status": "ERROR", "error": f"run dir missing: {run_dir}"}, ensure_ascii=True))
        return 2

    since = parse_iso_utc(args.since)
    until = parse_iso_utc(args.until)

    traces: list[dict[str, Any]] = []
    run_files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for path in run_files:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for line_no, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            row_at = parse_iso_utc(as_text(row.get("at")))
            if since and row_at and row_at < since:
                continue
            if until and row_at and row_at > until:
                continue
            traces.append(build_trace(row=row, source_file=str(path), line_no=line_no))

    if args.max_runs > 0 and len(traces) > args.max_runs:
        traces = traces[-args.max_runs :]

    task_counts = Counter(trace.get("taskClass") for trace in traces)
    result_counts = Counter(trace.get("result") for trace in traces)
    non_forced_count = sum(1 for t in traces if t.get("safetyFlags", {}).get("nonForcedFallback") is True)

    stamp = now_iso_utc().replace(":", "-")
    day = stamp[:10]
    capture_payload = {
        "capturedAt": now_iso_utc(),
        "workspace": str(workspace),
        "runDir": str(run_dir),
        "traceCount": len(traces),
        "traces": traces,
    }
    capture_path = out_dir / day / f"learning-traces-{stamp}.json"
    latest_path = out_dir / "latest.json"
    manifest_path = out_dir / "latest-manifest.json"

    write_json(capture_path, capture_payload)
    write_json(latest_path, capture_payload)
    write_json(
        manifest_path,
        {
            "capturedAt": capture_payload["capturedAt"],
            "traceCount": len(traces),
            "taskCounts": dict(task_counts),
            "resultCounts": dict(result_counts),
            "nonForcedFallbackCount": non_forced_count,
            "capturePath": str(capture_path),
        },
    )

    status = "PASS" if traces else "WARN"
    print(
        json.dumps(
            {
                "status": status,
                "traceCount": len(traces),
                "taskCounts": dict(task_counts),
                "resultCounts": dict(result_counts),
                "nonForcedFallbackCount": non_forced_count,
                "capturePath": str(capture_path),
                "latestPath": str(latest_path),
            },
            ensure_ascii=True,
        )
    )
    return 0 if traces else 1


if __name__ == "__main__":
    raise SystemExit(main())
