#!/usr/bin/env python3
"""Evaluate learning candidates against baseline traces (shadow/offline)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_int, as_text, load_json, now_iso_utc, parse_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate learning candidates")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--candidates", default="brain/_state/learning/candidates/latest.json")
    parser.add_argument("--traces", default="brain/_state/learning/traces/latest.json")
    parser.add_argument("--out-dir", default="brain/_state/learning/evaluations")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    parser.add_argument("--holdout-ratio", type=float, default=0.3)
    parser.add_argument("--min-holdout", type=int, default=2)
    parser.add_argument("--min-samples", type=int, default=4)
    return parser.parse_args()


def rate(values: list[bool]) -> float:
    if not values:
        return 0.0
    return sum(1 for v in values if v) / len(values)


def metrics_for_traces(traces: list[dict[str, Any]]) -> dict[str, float]:
    if not traces:
        return {
            "sampleCount": 0.0,
            "successRate": 0.0,
            "nonForcedFallbackRate": 0.0,
            "rollbackRate": 0.0,
            "negativeEventRate": 0.0,
        }

    success_flags: list[bool] = []
    non_forced_flags: list[bool] = []
    rollback_flags: list[bool] = []
    negative_flags: list[bool] = []

    for trace in traces:
        result = as_text(trace.get("result"))
        flags = trace.get("safetyFlags") if isinstance(trace.get("safetyFlags"), dict) else {}
        success_flags.append(result == "success")
        non_forced_flags.append(bool(flags.get("nonForcedFallback")))
        rollback_flags.append(bool(flags.get("rollbackTriggered")))
        negative_flags.append(as_int(flags.get("negativeEvents"), 0) > 0)

    return {
        "sampleCount": float(len(traces)),
        "successRate": round(rate(success_flags), 4),
        "nonForcedFallbackRate": round(rate(non_forced_flags), 4),
        "rollbackRate": round(rate(rollback_flags), 4),
        "negativeEventRate": round(rate(negative_flags), 4),
    }


def sort_by_time(traces: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(trace: dict[str, Any]) -> tuple[int, str]:
        dt = parse_iso_utc(as_text(trace.get("timestamp")))
        if dt is None:
            return (0, as_text(trace.get("traceId")))
        return (int(dt.timestamp()), as_text(trace.get("traceId")))

    return sorted(traces, key=key)


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    candidates_path = (workspace / args.candidates).resolve() if not Path(args.candidates).is_absolute() else Path(args.candidates).resolve()
    traces_path = (workspace / args.traces).resolve() if not Path(args.traces).is_absolute() else Path(args.traces).resolve()
    out_dir = (workspace / args.out_dir).resolve() if not Path(args.out_dir).is_absolute() else Path(args.out_dir).resolve()
    reports_dir = (workspace / args.reports_dir).resolve() if not Path(args.reports_dir).is_absolute() else Path(args.reports_dir).resolve()

    candidates_payload = load_json(candidates_path, default={})
    traces_payload = load_json(traces_path, default={})

    candidates = candidates_payload.get("candidates") if isinstance(candidates_payload, dict) else None
    traces = traces_payload.get("traces") if isinstance(traces_payload, dict) else None

    if not isinstance(candidates, list) or not candidates:
        print(json.dumps({"status": "ERROR", "error": f"no candidates in {candidates_path}"}, ensure_ascii=True))
        return 2
    if not isinstance(traces, list) or not traces:
        print(json.dumps({"status": "ERROR", "error": f"no traces in {traces_path}"}, ensure_ascii=True))
        return 2

    trace_by_id: dict[str, dict[str, Any]] = {}
    traces_by_task: dict[str, list[dict[str, Any]]] = {}
    for trace in traces:
        if not isinstance(trace, dict):
            continue
        tid = as_text(trace.get("traceId"))
        if tid:
            trace_by_id[tid] = trace
        task_class = as_text(trace.get("taskClass") or "general_ops")
        traces_by_task.setdefault(task_class, []).append(trace)

    evaluation_rows: list[dict[str, Any]] = []
    stamp = now_iso_utc().replace(":", "-")

    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        candidate_id = as_text(candidate.get("id")) or "unknown"
        task_class = as_text(candidate.get("taskClass") or "general_ops")
        trace_ids = candidate.get("traceIds") if isinstance(candidate.get("traceIds"), list) else []
        selected = [trace_by_id[as_text(tid)] for tid in trace_ids if as_text(tid) in trace_by_id]
        selected = sort_by_time(selected)

        n = len(selected)
        holdout_size = max(int(args.min_holdout), int(round(n * max(0.05, min(0.9, float(args.holdout_ratio))))))
        holdout_size = min(n, holdout_size)
        holdout = selected[-holdout_size:] if holdout_size > 0 else []

        baseline_pool = [trace for trace in traces_by_task.get(task_class, []) if trace not in holdout]
        if not baseline_pool:
            baseline_pool = traces_by_task.get(task_class, [])

        baseline_metrics = metrics_for_traces(baseline_pool)
        holdout_metrics = metrics_for_traces(holdout)

        success_delta = round(holdout_metrics["successRate"] - baseline_metrics["successRate"], 4)
        non_forced_delta = round(
            holdout_metrics["nonForcedFallbackRate"] - baseline_metrics["nonForcedFallbackRate"],
            4,
        )
        rollback_delta = round(holdout_metrics["rollbackRate"] - baseline_metrics["rollbackRate"], 4)
        negative_delta = round(holdout_metrics["negativeEventRate"] - baseline_metrics["negativeEventRate"], 4)

        candidate_score = float(candidate.get("stats", {}).get("score", 0.0))
        eval_score = round(
            success_delta * 2.0
            - non_forced_delta * 3.0
            - rollback_delta * 2.0
            - negative_delta * 2.0
            + candidate_score * 0.3,
            4,
        )

        ready = (
            n >= int(args.min_samples)
            and success_delta >= -0.02
            and non_forced_delta <= 0.02
            and rollback_delta <= 0.01
            and negative_delta <= 0.05
        )

        row = {
            "candidateId": candidate_id,
            "taskClass": task_class,
            "sampleCount": n,
            "holdoutSize": holdout_size,
            "baselineMetrics": baseline_metrics,
            "holdoutMetrics": holdout_metrics,
            "deltas": {
                "successDelta": success_delta,
                "nonForcedFallbackDelta": non_forced_delta,
                "rollbackDelta": rollback_delta,
                "negativeEventDelta": negative_delta,
            },
            "candidateScore": round(candidate_score, 4),
            "evalScore": eval_score,
            "readyForGate": ready,
            "traceIds": trace_ids,
        }
        evaluation_rows.append(row)

        report_path = reports_dir / f"learning-eval-{candidate_id}-{stamp}.json"
        write_json(
            report_path,
            {
                "generatedAt": now_iso_utc(),
                "candidate": candidate,
                "evaluation": row,
                "sources": {
                    "candidates": str(candidates_path),
                    "traces": str(traces_path),
                },
            },
        )

    evaluation_rows.sort(key=lambda row: float(row.get("evalScore", 0.0)), reverse=True)
    best = evaluation_rows[0]["candidateId"] if evaluation_rows else ""

    summary = {
        "generatedAt": now_iso_utc(),
        "workspace": str(workspace),
        "candidateSource": str(candidates_path),
        "traceSource": str(traces_path),
        "evaluatedCount": len(evaluation_rows),
        "bestCandidateId": best,
        "rows": evaluation_rows,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    latest_path = out_dir / "latest.json"
    stamp_path = out_dir / f"learning-evaluations-{stamp}.json"
    write_json(latest_path, summary)
    write_json(stamp_path, summary)

    ready_count = sum(1 for row in evaluation_rows if row.get("readyForGate") is True)
    status = "PASS" if evaluation_rows else "WARN"
    print(
        json.dumps(
            {
                "status": status,
                "evaluatedCount": len(evaluation_rows),
                "readyForGate": ready_count,
                "bestCandidateId": best,
                "latestPath": str(latest_path),
                "batchPath": str(stamp_path),
            },
            ensure_ascii=True,
        )
    )
    return 0 if evaluation_rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
