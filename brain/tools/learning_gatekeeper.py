#!/usr/bin/env python3
"""Apply hard gates to learning evaluation results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning gatekeeper")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--evaluations", default="brain/_state/learning/evaluations/latest.json")
    parser.add_argument("--traces", default="brain/_state/learning/traces/latest.json")
    parser.add_argument("--candidates", default="brain/_state/learning/candidates/latest.json")
    parser.add_argument("--out-dir", default="brain/_state/learning/gates")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--min-samples", type=int, default=6)
    parser.add_argument("--min-success-delta", type=float, default=0.0)
    parser.add_argument("--max-nonforced-delta", type=float, default=0.02)
    parser.add_argument("--max-rollback-delta", type=float, default=0.0)
    parser.add_argument("--max-negative-delta", type=float, default=0.05)
    parser.add_argument("--min-eval-score", type=float, default=0.0)
    parser.add_argument("--min-pass-candidates", type=int, default=1)
    parser.add_argument("--router-min-coverage", type=float, default=0.3)
    parser.add_argument("--router-min-precision-lift", type=float, default=0.04)
    parser.add_argument("--router-min-risk-drop", type=float, default=0.04)
    parser.add_argument("--router-min-confidence", type=float, default=0.7)
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def confidence_from_eval(eval_score: float) -> float:
    conf = 0.5 + (float(eval_score) / 2.0)
    if conf < 0.0:
        return 0.0
    if conf > 0.99:
        return 0.99
    return round(conf, 4)


def safe_rate(num: int, den: int) -> float:
    if den <= 0:
        return 0.0
    return round(num / den, 4)


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    eval_path = resolve_path(workspace, args.evaluations)
    traces_path = resolve_path(workspace, args.traces)
    candidates_path = resolve_path(workspace, args.candidates)
    out_dir = resolve_path(workspace, args.out_dir)
    reports_dir = resolve_path(workspace, args.reports_dir)
    registry_path = resolve_path(workspace, args.registry)

    failures: list[str] = []
    for required in (eval_path, traces_path, candidates_path):
        if not required.exists():
            failures.append(f"missing artifact: {required}")

    evaluations_payload = load_json(eval_path, default={})
    rows = evaluations_payload.get("rows") if isinstance(evaluations_payload, dict) else None
    if not isinstance(rows, list):
        rows = []

    traces_payload = load_json(traces_path, default={})
    traces = traces_payload.get("traces") if isinstance(traces_payload, dict) else None
    if not isinstance(traces, list):
        traces = []

    registry = load_json(registry_path, default={})
    incumbent_candidate_id = as_text(registry.get("activeCandidateId") if isinstance(registry, dict) else "").strip()

    passed: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for row in rows:
        if not isinstance(row, dict):
            continue
        candidate_id = as_text(row.get("candidateId"))
        deltas = row.get("deltas") if isinstance(row.get("deltas"), dict) else {}

        checks = {
            "samples": float(row.get("sampleCount", 0.0)) >= float(args.min_samples),
            "successDelta": float(deltas.get("successDelta", 0.0)) >= float(args.min_success_delta),
            "nonForcedDelta": float(deltas.get("nonForcedFallbackDelta", 0.0)) <= float(args.max_nonforced_delta),
            "rollbackDelta": float(deltas.get("rollbackDelta", 0.0)) <= float(args.max_rollback_delta),
            "negativeDelta": float(deltas.get("negativeEventDelta", 0.0)) <= float(args.max_negative_delta),
            "evalScore": float(row.get("evalScore", 0.0)) >= float(args.min_eval_score),
            "readyForGate": bool(row.get("readyForGate") is True),
        }

        enriched = {
            "candidateId": candidate_id,
            "taskClass": row.get("taskClass"),
            "evalScore": row.get("evalScore"),
            "sampleCount": row.get("sampleCount"),
            "deltas": deltas,
            "checks": checks,
        }

        if all(checks.values()):
            passed.append(enriched)
        else:
            rejected.append(enriched)

    passed.sort(key=lambda r: float(r.get("evalScore") or 0.0), reverse=True)

    total_traces = 0
    baseline_success = 0
    baseline_risk = 0
    task_stats: dict[str, dict[str, int]] = {}

    for trace in traces:
        if not isinstance(trace, dict):
            continue
        total_traces += 1
        task_class = as_text(trace.get("taskClass") or "general_ops").strip() or "general_ops"
        bucket = task_stats.setdefault(task_class, {"total": 0, "success": 0, "risk": 0})
        bucket["total"] += 1

        result = as_text(trace.get("result"))
        flags = trace.get("safetyFlags") if isinstance(trace.get("safetyFlags"), dict) else {}
        is_success = result == "success"
        is_risk = bool(flags.get("nonForcedFallback")) or bool(flags.get("rollbackTriggered")) or float(flags.get("negativeEvents") or 0.0) > 0.0

        if is_success:
            baseline_success += 1
            bucket["success"] += 1
        if is_risk:
            baseline_risk += 1
            bucket["risk"] += 1

    baseline_success_rate = safe_rate(baseline_success, total_traces)
    baseline_risk_rate = safe_rate(baseline_risk, total_traces)

    router_ready_candidates: list[dict[str, Any]] = []
    for row in passed:
        deltas = row.get("deltas") if isinstance(row.get("deltas"), dict) else {}
        task_class = as_text(row.get("taskClass") or "general_ops").strip() or "general_ops"
        stats = task_stats.get(task_class, {"total": 0, "success": 0, "risk": 0})

        confidence = confidence_from_eval(float(row.get("evalScore") or 0.0))
        preconditions_ok = (
            float(deltas.get("nonForcedFallbackDelta", 999.0)) <= float(args.max_nonforced_delta)
            and float(deltas.get("rollbackDelta", 999.0)) <= float(args.max_rollback_delta)
            and float(deltas.get("negativeEventDelta", 999.0)) <= float(args.max_negative_delta)
            and confidence >= float(args.router_min_confidence)
        )

        coverage = safe_rate(int(stats.get("total", 0)), total_traces)
        fastpath_precision = safe_rate(int(stats.get("success", 0)), int(stats.get("total", 0)))
        fastpath_risk_rate = safe_rate(int(stats.get("risk", 0)), int(stats.get("total", 0)))
        precision_lift = round(fastpath_precision - baseline_success_rate, 4)
        risk_drop = round(baseline_risk_rate - fastpath_risk_rate, 4)

        router_ok = (
            preconditions_ok
            and coverage >= float(args.router_min_coverage)
            and precision_lift >= float(args.router_min_precision_lift)
            and risk_drop >= float(args.router_min_risk_drop)
        )

        estimate = {
            "status": "PASS" if router_ok else "FAIL",
            "taskClassTraceCount": int(stats.get("total", 0)),
            "traceCount": int(total_traces),
            "coverage": coverage,
            "baselineSuccessRate": baseline_success_rate,
            "baselineRiskRate": baseline_risk_rate,
            "fastpathPrecision": fastpath_precision,
            "fastpathRiskRate": fastpath_risk_rate,
            "precisionLift": precision_lift,
            "riskDrop": risk_drop,
            "confidence": confidence,
            "preconditionsOk": bool(preconditions_ok),
            "thresholds": {
                "coverage": float(args.router_min_coverage),
                "precisionLift": float(args.router_min_precision_lift),
                "riskDrop": float(args.router_min_risk_drop),
                "confidence": float(args.router_min_confidence),
            },
        }
        row["routerGateEstimate"] = estimate
        if router_ok:
            router_ready_candidates.append(row)

    incumbent_retained = False
    if len(passed) < int(args.min_pass_candidates):
        if incumbent_candidate_id:
            incumbent_retained = True
        else:
            failures.append(f"passed candidates {len(passed)} < required {int(args.min_pass_candidates)}")

    status = "PASS" if not failures else "FAIL"
    recommended = ""
    recommended_source = ""
    if router_ready_candidates:
        router_ready_candidates.sort(key=lambda r: float(r.get("evalScore") or 0.0), reverse=True)
        recommended = as_text(router_ready_candidates[0].get("candidateId")).strip()
        recommended_source = "router_gate_ready"
    elif passed:
        recommended = as_text(passed[0].get("candidateId")).strip()
        recommended_source = "top_eval_score"
    elif incumbent_retained:
        recommended = incumbent_candidate_id
        recommended_source = "incumbent_retained"

    stamp = now_iso_utc().replace(":", "-")
    report = {
        "generatedAt": now_iso_utc(),
        "status": status,
        "workspace": str(workspace),
        "inputs": {
            "evaluations": str(eval_path),
            "traces": str(traces_path),
            "candidates": str(candidates_path),
            "registry": str(registry_path),
        },
        "thresholds": {
            "minSamples": int(args.min_samples),
            "minSuccessDelta": float(args.min_success_delta),
            "maxNonForcedDelta": float(args.max_nonforced_delta),
            "maxRollbackDelta": float(args.max_rollback_delta),
            "maxNegativeDelta": float(args.max_negative_delta),
            "minEvalScore": float(args.min_eval_score),
            "minPassCandidates": int(args.min_pass_candidates),
            "routerMinCoverage": float(args.router_min_coverage),
            "routerMinPrecisionLift": float(args.router_min_precision_lift),
            "routerMinRiskDrop": float(args.router_min_risk_drop),
            "routerMinConfidence": float(args.router_min_confidence),
        },
        "passedCandidates": passed,
        "rejectedCandidates": rejected,
        "recommendedCandidateId": recommended,
        "recommendedCandidateSource": recommended_source,
        "routerReadyCandidateCount": len(router_ready_candidates),
        "incumbentRetained": incumbent_retained,
        "incumbentCandidateId": incumbent_candidate_id,
        "failures": failures,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    latest_path = out_dir / "latest.json"
    batch_path = out_dir / f"learning-gate-{stamp}.json"
    report_path = reports_dir / f"learning-gate-report-{stamp}.json"
    write_json(latest_path, report)
    write_json(batch_path, report)
    write_json(report_path, report)

    print(
        json.dumps(
            {
                "status": status,
                "passedCandidates": len(passed),
                "rejectedCandidates": len(rejected),
                "recommendedCandidateId": recommended,
                "recommendedCandidateSource": recommended_source,
                "routerReadyCandidateCount": len(router_ready_candidates),
                "incumbentRetained": incumbent_retained,
                "incumbentCandidateId": incumbent_candidate_id,
                "latestPath": str(latest_path),
                "reportPath": str(report_path),
                "failures": failures,
            },
            ensure_ascii=True,
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
