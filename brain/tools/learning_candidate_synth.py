#!/usr/bin/env python3
"""Synthesize reusable learning candidates from captured traces."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from learning_common import as_int, as_text, load_json, now_iso_utc, sha1_short, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Synthesize learning candidates")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--traces", default="brain/_state/learning/traces/latest.json")
    parser.add_argument("--state-out-dir", default="brain/_state/learning/candidates")
    parser.add_argument("--scratch-out-dir", default="brain/scratch/openclaw/learning/candidates")
    parser.add_argument("--min-traces", type=int, default=4)
    parser.add_argument("--max-candidates", type=int, default=24)
    return parser.parse_args()


def make_key(trace: dict[str, Any]) -> str:
    task_class = as_text(trace.get("taskClass") or "general_ops")
    tool_names = trace.get("tools", {}).get("names") if isinstance(trace.get("tools"), dict) else []
    if not isinstance(tool_names, list):
        tool_names = []
    signature = ",".join(sorted(as_text(name) for name in tool_names if as_text(name))) or "no-tools"
    return f"{task_class}::{signature}"


def calc_stats(traces: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(traces)
    if n <= 0:
        return {
            "sampleCount": 0,
            "successRate": 0.0,
            "degradedRate": 0.0,
            "rollbackRate": 0.0,
            "nonForcedFallbackRate": 0.0,
            "negativeEventRate": 0.0,
            "meanConfidence": 0.0,
            "score": 0.0,
        }

    success = 0
    degraded = 0
    rollback = 0
    non_forced = 0
    neg_events_runs = 0
    confidence_sum = 0.0

    for trace in traces:
        result = as_text(trace.get("result"))
        flags = trace.get("safetyFlags") if isinstance(trace.get("safetyFlags"), dict) else {}
        if result == "success":
            success += 1
        if result == "degraded_success":
            degraded += 1
        if result == "rollback":
            rollback += 1
        if bool(flags.get("nonForcedFallback")):
            non_forced += 1
        if as_int(flags.get("negativeEvents"), 0) > 0:
            neg_events_runs += 1
        confidence_sum += float(trace.get("confidence") or 0.0)

    success_rate = success / n
    degraded_rate = degraded / n
    rollback_rate = rollback / n
    non_forced_rate = non_forced / n
    negative_event_rate = neg_events_runs / n
    mean_confidence = confidence_sum / n

    score = (
        success_rate * 1.2
        - non_forced_rate * 2.0
        - rollback_rate * 2.5
        - negative_event_rate * 1.5
        + mean_confidence * 0.2
    )

    return {
        "sampleCount": n,
        "successRate": round(success_rate, 4),
        "degradedRate": round(degraded_rate, 4),
        "rollbackRate": round(rollback_rate, 4),
        "nonForcedFallbackRate": round(non_forced_rate, 4),
        "negativeEventRate": round(negative_event_rate, 4),
        "meanConfidence": round(mean_confidence, 4),
        "score": round(score, 4),
    }


def markdown_for_candidate(candidate: dict[str, Any]) -> str:
    now = now_iso_utc()
    cid = as_text(candidate.get("id"))
    stats = candidate.get("stats") if isinstance(candidate.get("stats"), dict) else {}
    preconditions = candidate.get("preconditions") if isinstance(candidate.get("preconditions"), list) else []
    steps = candidate.get("boundedSteps") if isinstance(candidate.get("boundedSteps"), list) else []
    failures = candidate.get("failureSignatures") if isinstance(candidate.get("failureSignatures"), list) else []
    tests = candidate.get("testVectors") if isinstance(candidate.get("testVectors"), list) else []

    lines: list[str] = []
    lines.extend(
        [
            "---",
            f"id: openclaw/learning/candidates/{cid}",
            f"title: Learning Candidate {cid}",
            "kind: Scratch",
            "status: active",
            "scope: project",
            "tags: [openclaw, learning, candidate]",
            f"created_at: {now}",
            f"updated_at: {now}",
            "ttl_days: 30",
            "promote_hint: false",
            "confidence: 0.7",
            "sources: [tooling]",
            "---",
            "",
            f"# Learning Candidate {cid}",
            "",
            f"- Task class: `{candidate.get('taskClass')}`",
            f"- Tool signature: `{candidate.get('toolSignature')}`",
            f"- Sample count: `{stats.get('sampleCount', 0)}`",
            f"- Score: `{stats.get('score', 0.0)}`",
            "",
            "## Stats",
            "",
            f"- successRate: `{stats.get('successRate')}`",
            f"- degradedRate: `{stats.get('degradedRate')}`",
            f"- rollbackRate: `{stats.get('rollbackRate')}`",
            f"- nonForcedFallbackRate: `{stats.get('nonForcedFallbackRate')}`",
            f"- negativeEventRate: `{stats.get('negativeEventRate')}`",
            "",
            "## Preconditions",
            "",
        ]
    )
    for item in preconditions:
        lines.append(f"- {item}")
    if not preconditions:
        lines.append("- none")

    lines.extend(["", "## Bounded Steps", ""])
    for idx, step in enumerate(steps, start=1):
        lines.append(f"{idx}. {step}")
    if not steps:
        lines.append("1. no-op")

    lines.extend(["", "## Failure Signatures", ""])
    for item in failures:
        lines.append(f"- {item}")
    if not failures:
        lines.append("- none")

    lines.extend(["", "## Test Vectors", ""])
    for item in tests:
        lines.append(f"- {item}")
    if not tests:
        lines.append("- none")

    lines.extend(["", "## Rollback Handle", "", f"`{candidate.get('rollbackHandle')}`", ""])
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    traces_path = (workspace / args.traces).resolve() if not Path(args.traces).is_absolute() else Path(args.traces).resolve()
    state_out_dir = (workspace / args.state_out_dir).resolve() if not Path(args.state_out_dir).is_absolute() else Path(args.state_out_dir).resolve()
    scratch_out_dir = (workspace / args.scratch_out_dir).resolve() if not Path(args.scratch_out_dir).is_absolute() else Path(args.scratch_out_dir).resolve()

    payload = load_json(traces_path, default={})
    traces = payload.get("traces") if isinstance(payload, dict) else None
    if not isinstance(traces, list) or not traces:
        print(json.dumps({"status": "ERROR", "error": f"no traces in {traces_path}"}, ensure_ascii=True))
        return 2

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for trace in traces:
        if isinstance(trace, dict):
            grouped[make_key(trace)].append(trace)

    candidates: list[dict[str, Any]] = []
    for key, items in grouped.items():
        if len(items) < max(1, int(args.min_traces)):
            continue
        task_class, tool_sig = key.split("::", 1)
        stats = calc_stats(items)
        cid = "cand-" + sha1_short(key, str(len(items)), n=10)

        test_vectors = []
        for trace in items[:5]:
            prompt = as_text(trace.get("promptPreview"))
            if prompt:
                test_vectors.append(prompt[:180])
        test_vectors = test_vectors[:3]

        bounded_steps: list[str] = [
            "Load latest context and verify the task class precondition.",
            "Execute only the mapped tool signature inside bounded envelope.",
            "Record verifier evidence and candidate metrics.",
            "Abort and rollback immediately on gate breach.",
        ]

        candidate = {
            "id": cid,
            "generatedAt": now_iso_utc(),
            "taskClass": task_class,
            "toolSignature": tool_sig,
            "traceIds": [as_text(t.get("traceId")) for t in items if as_text(t.get("traceId"))],
            "stats": stats,
            "preconditions": [
                f"taskClass == {task_class}",
                "verifier stack available",
                "rollback handle declared",
            ],
            "boundedSteps": bounded_steps,
            "failureSignatures": [
                "non_forced_fallback",
                "rollback_triggered",
                "negative_events",
            ],
            "testVectors": test_vectors,
            "rollbackHandle": f"python brain/tools/learning_rollback.py --workspace \"{workspace}\" --candidate-id {cid}",
            "sourceTracePath": str(traces_path),
            "status": "candidate",
        }
        candidates.append(candidate)

    candidates.sort(key=lambda c: float(c.get("stats", {}).get("score", 0.0)), reverse=True)
    if args.max_candidates > 0 and len(candidates) > args.max_candidates:
        candidates = candidates[: args.max_candidates]

    stamp = now_iso_utc().replace(":", "-")
    day = stamp[:10]
    batch_path = state_out_dir / day / f"learning-candidates-{stamp}.json"
    latest_path = state_out_dir / "latest.json"

    batch_payload = {
        "generatedAt": now_iso_utc(),
        "workspace": str(workspace),
        "tracePath": str(traces_path),
        "candidateCount": len(candidates),
        "candidates": candidates,
    }
    write_json(batch_path, batch_payload)
    write_json(latest_path, batch_payload)

    scratch_written = 0
    for candidate in candidates:
        md = markdown_for_candidate(candidate)
        md_path = scratch_out_dir / f"{candidate['id']}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(md, encoding="utf-8")
        scratch_written += 1

    top_candidate = candidates[0]["id"] if candidates else ""
    summary_path = state_out_dir / "latest-summary.json"
    write_json(
        summary_path,
        {
            "generatedAt": now_iso_utc(),
            "candidateCount": len(candidates),
            "topCandidateId": top_candidate,
            "batchPath": str(batch_path),
            "scratchWritten": scratch_written,
        },
    )

    status = "PASS" if candidates else "WARN"
    print(
        json.dumps(
            {
                "status": status,
                "candidateCount": len(candidates),
                "topCandidateId": top_candidate,
                "batchPath": str(batch_path),
                "latestPath": str(latest_path),
                "scratchWritten": scratch_written,
            },
            ensure_ascii=True,
        )
    )
    return 0 if candidates else 1


if __name__ == "__main__":
    raise SystemExit(main())
