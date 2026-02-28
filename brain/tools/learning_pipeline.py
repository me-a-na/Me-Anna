#!/usr/bin/env python3
"""Run the full gated online skill learning pipeline (A->Z)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from learning_common import now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run learning pipeline A->Z")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--max-runs", type=int, default=500)
    parser.add_argument("--min-traces", type=int, default=4)
    parser.add_argument("--min-samples", type=int, default=6)
    parser.add_argument("--promote-if-pass", action="store_true")
    parser.add_argument("--reason", default="scheduled_a2z_pipeline")
    return parser.parse_args()


def parse_json_blob(text: str) -> dict[str, Any] | None:
    raw = text.strip()
    if not raw:
        return None
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        return None
    blob = raw[start : end + 1]
    try:
        payload = json.loads(blob)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def run_step(command: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(
        command,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    parsed = parse_json_blob((proc.stdout or "") + "\n" + (proc.stderr or ""))
    return {
        "command": command,
        "exitCode": int(proc.returncode),
        "stdout": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
        "parsed": parsed,
        "ok": bool(proc.returncode == 0),
    }


def digest_markdown(summary: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Learning Pipeline A->Z Run ({summary['runAt']})")
    lines.append("")
    lines.append(f"- Status: **{summary['status']}**")
    lines.append(f"- Workspace: `{summary['workspace']}`")
    lines.append(f"- Promote if pass: `{summary['promoteIfPass']}`")
    lines.append("")
    lines.append("## Step Results")
    lines.append("")
    for step in summary.get("steps", []):
        name = step.get("name")
        ok = step.get("ok")
        parsed = step.get("parsed") if isinstance(step.get("parsed"), dict) else {}
        lines.append(f"- **{name}**: {'PASS' if ok else 'FAIL'}")
        if parsed:
            status = parsed.get("status")
            if status is not None:
                lines.append(f"  - status: `{status}`")
            for key in ("traceCount", "candidateCount", "evaluatedCount", "passedCandidates", "recommendedCandidateId"):
                if key in parsed:
                    lines.append(f"  - {key}: `{parsed.get(key)}`")
    lines.append("")
    if summary.get("promotion"):
        promotion = summary["promotion"]
        lines.append("## Promotion")
        lines.append("")
        if promotion.get("skipped"):
            lines.append("- Result: SKIPPED")
            lines.append(f"- reason: `{promotion.get('reason','')}`")
        else:
            lines.append(f"- Result: {'PASS' if promotion.get('ok') else 'FAIL'}")
        parsed = promotion.get("parsed") if isinstance(promotion.get("parsed"), dict) else {}
        if parsed:
            lines.append(f"- candidateId: `{parsed.get('candidateId','')}`")
            lines.append(f"- activeAfter: `{parsed.get('activeAfter','')}`")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    tools_dir = workspace / "brain" / "tools"

    step_defs = [
        (
            "capture",
            [
                args.python,
                str(tools_dir / "learning_trace_capture.py"),
                "--workspace",
                str(workspace),
                "--max-runs",
                str(int(args.max_runs)),
            ],
        ),
        (
            "candidate_synth",
            [
                args.python,
                str(tools_dir / "learning_candidate_synth.py"),
                "--workspace",
                str(workspace),
                "--min-traces",
                str(int(args.min_traces)),
            ],
        ),
        (
            "evaluator",
            [
                args.python,
                str(tools_dir / "learning_evaluator.py"),
                "--workspace",
                str(workspace),
                "--min-samples",
                str(int(args.min_samples)),
            ],
        ),
        (
            "gatekeeper",
            [
                args.python,
                str(tools_dir / "learning_gatekeeper.py"),
                "--workspace",
                str(workspace),
                "--min-samples",
                str(int(args.min_samples)),
            ],
        ),
    ]

    step_results: list[dict[str, Any]] = []
    for name, cmd in step_defs:
        result = run_step(cmd, cwd=workspace)
        result["name"] = name
        step_results.append(result)

    gate_ok = bool(step_results[-1]["ok"]) if step_results else False
    gatekeeper_parsed = step_results[-1].get("parsed") if step_results and isinstance(step_results[-1].get("parsed"), dict) else {}
    try:
        passed_candidates = int(gatekeeper_parsed.get("passedCandidates", 0) or 0)
    except Exception:
        passed_candidates = 0
    promotion_eligible = passed_candidates > 0

    promotion_result: dict[str, Any] | None = None

    if args.promote_if_pass and gate_ok and promotion_eligible:
        promote_cmd = [
            args.python,
            str(tools_dir / "learning_promote.py"),
            "--workspace",
            str(workspace),
            "--reason",
            str(args.reason),
        ]
        promotion_result = run_step(promote_cmd, cwd=workspace)
        promotion_result["name"] = "promote"
    elif args.promote_if_pass and gate_ok and not promotion_eligible:
        promotion_result = {
            "name": "promote",
            "ok": True,
            "skipped": True,
            "reason": "no_gate_passed_candidate",
            "passedCandidates": passed_candidates,
        }

    status = "PASS"
    if any(not step.get("ok") for step in step_results):
        status = "FAIL"
    if args.promote_if_pass and gate_ok and promotion_result and not promotion_result.get("ok"):
        status = "FAIL"

    run_at = now_iso_utc()
    stamp = run_at.replace(":", "-")
    summary = {
        "runAt": run_at,
        "status": status,
        "workspace": str(workspace),
        "promoteIfPass": bool(args.promote_if_pass),
        "steps": step_results,
        "promotion": promotion_result,
    }

    state_dir = workspace / "brain" / "_state" / "learning" / "pipeline"
    reports_dir = workspace / "brain" / "_state" / "reports"
    scratch_dir = workspace / "brain" / "scratch" / "openclaw" / "learning"

    latest_path = state_dir / "latest.json"
    batch_path = state_dir / f"learning-pipeline-{stamp}.json"
    report_path = reports_dir / f"learning-pipeline-report-{stamp}.json"
    digest_path = scratch_dir / f"learning-pipeline-run-{stamp[:10]}.md"

    write_json(latest_path, summary)
    write_json(batch_path, summary)
    write_json(report_path, summary)
    digest_path.parent.mkdir(parents=True, exist_ok=True)
    digest_path.write_text(digest_markdown(summary), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": status,
                "latestPath": str(latest_path),
                "batchPath": str(batch_path),
                "reportPath": str(report_path),
                "digestPath": str(digest_path),
                "gateOk": gate_ok,
                "promotionRan": bool(promotion_result is not None and not promotion_result.get("skipped")),
                "promotionSkipped": bool(promotion_result is not None and promotion_result.get("skipped")),
            },
            ensure_ascii=True,
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
