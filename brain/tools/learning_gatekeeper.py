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
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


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

    incumbent_retained = False
    if len(passed) < int(args.min_pass_candidates):
        if incumbent_candidate_id:
            incumbent_retained = True
        else:
            failures.append(f"passed candidates {len(passed)} < required {int(args.min_pass_candidates)}")

    status = "PASS" if not failures else "FAIL"
    recommended = passed[0]["candidateId"] if passed else (incumbent_candidate_id if incumbent_retained else "")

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
        },
        "passedCandidates": passed,
        "rejectedCandidates": rejected,
        "recommendedCandidateId": recommended,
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
