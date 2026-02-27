#!/usr/bin/env python3
"""Route requests to fastpath candidate or deliberation fallback."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from learning_common import (
    append_jsonl,
    as_text,
    classify_task,
    load_json,
    now_iso_utc,
    write_json,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning fastpath router")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--prompt", default="")
    parser.add_argument("--task-class", default="")
    parser.add_argument("--session-key", default="")
    parser.add_argument("--mode", choices=["shadow", "active", "auto"], default="auto")
    parser.add_argument("--min-confidence", type=float, default=0.7)
    parser.add_argument("--state", default="brain/_state/learning/router-state.json")
    parser.add_argument("--registry", default="brain/_state/learning/registry.json")
    parser.add_argument("--gates", default="brain/_state/learning/gates/latest.json")
    parser.add_argument("--evaluations", default="brain/_state/learning/evaluations/latest.json")
    parser.add_argument("--candidates", default="brain/_state/learning/candidates/latest.json")
    parser.add_argument("--decisions-log", default="brain/_state/learning/router-decisions.jsonl")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def resolve_path(workspace: Path, value: str) -> Path:
    raw = Path(value)
    return raw.resolve() if raw.is_absolute() else (workspace / raw).resolve()


def load_router_mode(path: Path) -> str:
    state = load_json(path, default={})
    if isinstance(state, dict):
        mode = as_text(state.get("mode")).strip().lower()
        if mode in {"shadow", "active"}:
            return mode
    return "shadow"


def confidence_from_eval(eval_score: float) -> float:
    conf = 0.5 + (eval_score / 2.0)
    if conf < 0.0:
        return 0.0
    if conf > 0.99:
        return 0.99
    return round(conf, 4)


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()

    state_path = resolve_path(workspace, args.state)
    registry_path = resolve_path(workspace, args.registry)
    gates_path = resolve_path(workspace, args.gates)
    evals_path = resolve_path(workspace, args.evaluations)
    candidates_path = resolve_path(workspace, args.candidates)
    decisions_log = resolve_path(workspace, args.decisions_log)

    requested_mode = args.mode
    mode = load_router_mode(state_path) if requested_mode == "auto" else requested_mode

    registry = load_json(registry_path, default={})
    gates = load_json(gates_path, default={})
    evals = load_json(evals_path, default={})
    candidates = load_json(candidates_path, default={})

    active_candidate_id = ""
    if isinstance(registry, dict):
        active_candidate_id = as_text(registry.get("activeCandidateId")).strip()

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

    task_class = as_text(args.task_class).strip() or classify_task(as_text(args.prompt))
    prompt = as_text(args.prompt)

    candidate = candidate_by_id.get(active_candidate_id)
    eval_row = eval_by_id.get(active_candidate_id)

    reason = "fallback:no-active-candidate"
    route = "deliberation"
    shadow_fastpath = False
    confidence = 0.0

    if active_candidate_id and active_candidate_id in passed_ids and candidate and eval_row:
        candidate_task = as_text(candidate.get("taskClass") or "general_ops")
        task_match = candidate_task == task_class
        deltas = eval_row.get("deltas") if isinstance(eval_row.get("deltas"), dict) else {}
        nonforced_delta = float(deltas.get("nonForcedFallbackDelta", 999.0))
        rollback_delta = float(deltas.get("rollbackDelta", 999.0))
        negative_delta = float(deltas.get("negativeEventDelta", 999.0))

        preconditions_ok = task_match and nonforced_delta <= 0.02 and rollback_delta <= 0.0 and negative_delta <= 0.05
        confidence = confidence_from_eval(float(eval_row.get("evalScore") or 0.0))

        if preconditions_ok and confidence >= float(args.min_confidence):
            if mode == "active":
                route = "fastpath"
                reason = "active:matched-preconditions"
            else:
                route = "deliberation"
                shadow_fastpath = True
                reason = "shadow:would-fastpath"
        else:
            reason = "fallback:precondition-mismatch-or-low-confidence"

    decision = {
        "ts": now_iso_utc(),
        "mode": mode,
        "route": route,
        "reason": reason,
        "shadowFastpath": shadow_fastpath,
        "confidence": confidence,
        "minConfidence": float(args.min_confidence),
        "taskClass": task_class,
        "sessionKey": as_text(args.session_key),
        "promptPreview": prompt[:200],
        "activeCandidateId": active_candidate_id,
    }

    if not args.dry_run and prompt.strip():
        append_jsonl(decisions_log, decision)

    print(json.dumps({"status": "PASS", **decision}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
