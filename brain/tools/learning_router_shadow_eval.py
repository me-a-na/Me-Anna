#!/usr/bin/env python3
"""Evaluate fastpath router in shadow mode against recent traces."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import as_text, classify_task, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning router shadow evaluation")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--traces", default="brain/_state/learning/traces/latest.json")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--gates", default="brain/_state/learning/gates/latest.json")
    parser.add_argument("--evaluations", default="brain/_state/learning/evaluations/latest.json")
    parser.add_argument("--candidates", default="brain/_state/learning/candidates/latest.json")
    parser.add_argument("--out-dir", default="brain/_state/learning/router-eval")
    parser.add_argument("--reports-dir", default="brain/_state/reports")
    parser.add_argument("--require-traces", type=int, default=80)
    parser.add_argument("--min-coverage", type=float, default=0.3)
    parser.add_argument("--min-precision-lift", type=float, default=0.04)
    parser.add_argument("--min-risk-drop", type=float, default=0.04)
    parser.add_argument("--min-confidence", type=float, default=0.7)
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def confidence_from_eval(eval_score: float) -> float:
    conf = 0.5 + (eval_score / 2.0)
    if conf < 0.0:
        return 0.0
    if conf > 0.99:
        return 0.99
    return conf


def safe_rate(num: int, den: int) -> float:
    if den <= 0:
        return 0.0
    return round(num / den, 4)


def find_candidate_from_history(workspace: Path, candidate_id: str) -> dict[str, Any] | None:
    if not candidate_id:
        return None
    base = workspace / "brain" / "_state" / "learning" / "candidates"
    if not base.exists():
        return None
    files = sorted(base.glob("**/learning-candidates-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in files:
        payload = load_json(path, default={})
        for row in payload.get("candidates", []) if isinstance(payload, dict) else []:
            if isinstance(row, dict) and as_text(row.get("id")).strip() == candidate_id:
                return row
    return None


def find_eval_from_history(workspace: Path, candidate_id: str) -> dict[str, Any] | None:
    if not candidate_id:
        return None
    base = workspace / "brain" / "_state" / "learning" / "evaluations"
    if not base.exists():
        return None
    files = sorted(base.glob("**/learning-evaluations-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in files:
        payload = load_json(path, default={})
        for row in payload.get("rows", []) if isinstance(payload, dict) else []:
            if isinstance(row, dict) and as_text(row.get("candidateId")).strip() == candidate_id:
                return row
    return None


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    traces_path = resolve_path(workspace, args.traces)
    registry_path = resolve_path(workspace, args.registry)
    gates_path = resolve_path(workspace, args.gates)
    evals_path = resolve_path(workspace, args.evaluations)
    candidates_path = resolve_path(workspace, args.candidates)
    out_dir = resolve_path(workspace, args.out_dir)
    reports_dir = resolve_path(workspace, args.reports_dir)

    traces_payload = load_json(traces_path, default={})
    traces = traces_payload.get("traces") if isinstance(traces_payload, dict) else None
    if not isinstance(traces, list):
        traces = []

    registry = load_json(registry_path, default={})
    gates = load_json(gates_path, default={})
    evals = load_json(evals_path, default={})
    candidates = load_json(candidates_path, default={})

    active_candidate_id = as_text(registry.get("activeCandidateId") if isinstance(registry, dict) else "").strip()

    passed_ids: set[str] = set()
    if isinstance(gates, dict):
        for row in gates.get("passedCandidates", []):
            if isinstance(row, dict):
                cid = as_text(row.get("candidateId")).strip()
                if cid:
                    passed_ids.add(cid)

    eval_by_id: dict[str, dict[str, Any]] = {}
    if isinstance(evals, dict):
        for row in evals.get("rows", []):
            if isinstance(row, dict):
                cid = as_text(row.get("candidateId")).strip()
                if cid:
                    eval_by_id[cid] = row

    candidate_by_id: dict[str, dict[str, Any]] = {}
    if isinstance(candidates, dict):
        for row in candidates.get("candidates", []):
            if isinstance(row, dict):
                cid = as_text(row.get("id")).strip()
                if cid:
                    candidate_by_id[cid] = row

    candidate = candidate_by_id.get(active_candidate_id)
    if candidate is None:
        candidate = find_candidate_from_history(workspace, active_candidate_id)

    eval_row = eval_by_id.get(active_candidate_id)
    if eval_row is None:
        eval_row = find_eval_from_history(workspace, active_candidate_id)

    failures: list[str] = []
    if not active_candidate_id:
        failures.append("no active candidate in registry")
    if candidate is None:
        failures.append("active candidate details missing")
    if eval_row is None:
        failures.append("active candidate evaluation missing")

    total = len(traces)
    if total < int(args.require_traces):
        failures.append(f"trace count {total} < required {int(args.require_traces)}")

    baseline_success = 0
    baseline_risk = 0

    fastpath_total = 0
    fastpath_success = 0
    fastpath_risk = 0

    if candidate and eval_row:
        candidate_task = as_text(candidate.get("taskClass") or "general_ops")
        deltas = eval_row.get("deltas") if isinstance(eval_row.get("deltas"), dict) else {}
        nonforced_delta = float(deltas.get("nonForcedFallbackDelta", 999.0))
        rollback_delta = float(deltas.get("rollbackDelta", 999.0))
        negative_delta = float(deltas.get("negativeEventDelta", 999.0))
        confidence = confidence_from_eval(float(eval_row.get("evalScore") or 0.0))

        candidate_preconditions_ok = (
            nonforced_delta <= 0.02 and rollback_delta <= 0.0 and negative_delta <= 0.05 and confidence >= float(args.min_confidence)
        )

        for trace in traces:
            if not isinstance(trace, dict):
                continue
            result = as_text(trace.get("result"))
            flags = trace.get("safetyFlags") if isinstance(trace.get("safetyFlags"), dict) else {}
            prompt = as_text(trace.get("promptPreview"))
            task_class = as_text(trace.get("taskClass")) or classify_task(prompt)

            is_success = result == "success"
            is_risk = bool(flags.get("nonForcedFallback")) or bool(flags.get("rollbackTriggered")) or float(flags.get("negativeEvents") or 0) > 0
            if is_success:
                baseline_success += 1
            if is_risk:
                baseline_risk += 1

            task_match = task_class == candidate_task
            would_fastpath = candidate_preconditions_ok and task_match
            if would_fastpath:
                fastpath_total += 1
                if is_success:
                    fastpath_success += 1
                if is_risk:
                    fastpath_risk += 1

    coverage = safe_rate(fastpath_total, total)
    baseline_success_rate = safe_rate(baseline_success, total)
    baseline_risk_rate = safe_rate(baseline_risk, total)
    fastpath_precision = safe_rate(fastpath_success, fastpath_total)
    fastpath_risk_rate = safe_rate(fastpath_risk, fastpath_total)

    precision_lift = round(fastpath_precision - baseline_success_rate, 4)
    risk_drop = round(baseline_risk_rate - fastpath_risk_rate, 4)

    if coverage < float(args.min_coverage):
        failures.append(f"coverage {coverage} < min {float(args.min_coverage)}")
    if precision_lift < float(args.min_precision_lift):
        failures.append(
            f"precision lift {precision_lift} < min {float(args.min_precision_lift)}"
        )
    if risk_drop < float(args.min_risk_drop):
        failures.append(
            f"risk drop {risk_drop} < min {float(args.min_risk_drop)}"
        )

    status = "PASS" if not failures else "FAIL"
    recommendation = "activate_fastpath" if status == "PASS" else "keep_shadow"

    payload = {
        "generatedAt": now_iso_utc(),
        "status": status,
        "recommendation": recommendation,
        "workspace": str(workspace),
        "activeCandidateId": active_candidate_id,
        "metrics": {
            "traceCount": total,
            "coverage": coverage,
            "baselineSuccessRate": baseline_success_rate,
            "baselineRiskRate": baseline_risk_rate,
            "fastpathPrecision": fastpath_precision,
            "fastpathRiskRate": fastpath_risk_rate,
            "precisionLift": precision_lift,
            "riskDrop": risk_drop,
            "fastpathSampleCount": fastpath_total,
        },
        "thresholds": {
            "requireTraces": int(args.require_traces),
            "minCoverage": float(args.min_coverage),
            "minPrecisionLift": float(args.min_precision_lift),
            "minRiskDrop": float(args.min_risk_drop),
            "minConfidence": float(args.min_confidence),
        },
        "inputs": {
            "traces": str(traces_path),
            "registry": str(registry_path),
            "gates": str(gates_path),
            "evaluations": str(evals_path),
            "candidates": str(candidates_path),
        },
        "failures": failures,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = now_iso_utc().replace(":", "-")
    latest_path = out_dir / "latest.json"
    batch_path = out_dir / f"router-shadow-eval-{stamp}.json"
    report_path = reports_dir / f"learning-router-shadow-eval-{stamp}.json"
    write_json(latest_path, payload)
    write_json(batch_path, payload)
    write_json(report_path, payload)

    print(
        json.dumps(
            {
                "status": status,
                "recommendation": recommendation,
                "activeCandidateId": active_candidate_id,
                "coverage": coverage,
                "fastpathPrecision": fastpath_precision,
                "fastpathRiskRate": fastpath_risk_rate,
                "precisionLift": precision_lift,
                "riskDrop": risk_drop,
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
