#!/usr/bin/env python3
"""Extended pipeline: A->Z + router shadow eval + mode activation + done-done report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from learning_common import as_text, load_json, now_iso_utc, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Learning done-done pipeline")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--max-runs", type=int, default=300)
    parser.add_argument("--min-traces", type=int, default=6)
    parser.add_argument("--min-samples", type=int, default=6)
    parser.add_argument("--promote-if-pass", action="store_true")
    parser.add_argument("--reason", default="done_done_pipeline")
    parser.add_argument("--activate-router-if-pass", action="store_true")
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
        data = json.loads(blob)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def run_step(name: str, cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    parsed = parse_json_blob((proc.stdout or "") + "\n" + (proc.stderr or ""))
    return {
        "name": name,
        "command": cmd,
        "exitCode": int(proc.returncode),
        "ok": bool(proc.returncode == 0),
        "stdout": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
        "parsed": parsed,
    }


def read_active_candidate(registry_path: Path) -> str:
    data = load_json(registry_path, default={})
    if not isinstance(data, dict):
        return ""
    return as_text(data.get("activeCandidateId")).strip()


def markdown(summary: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Learning Done-Done Pipeline ({summary['runAt']})")
    lines.append("")
    lines.append(f"- Status: **{summary['status']}**")
    lines.append(f"- Workspace: `{summary['workspace']}`")
    lines.append("")
    lines.append("## Steps")
    lines.append("")
    for row in summary.get("steps", []):
        lines.append(f"- **{row.get('name')}**: {'PASS' if row.get('ok') else 'FAIL'}")
        parsed = row.get("parsed") if isinstance(row.get("parsed"), dict) else {}
        if parsed:
            if "status" in parsed:
                lines.append(f"  - status: `{parsed.get('status')}`")
            for key in (
                "recommendedCandidateId",
                "candidateId",
                "mode",
                "recommendation",
                "winner",
                "coverage",
                "precisionLift",
                "riskDrop",
            ):
                if key in parsed:
                    lines.append(f"  - {key}: `{parsed.get(key)}`")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    tools_dir = workspace / "brain" / "tools"
    registry_path = workspace / "brain" / "_state" / "learning" / "registry.json"

    active_before = read_active_candidate(registry_path)

    steps: list[dict[str, Any]] = []

    steps.append(
        run_step(
            "a2z_pipeline",
            [
                args.python,
                str(tools_dir / "learning_pipeline.py"),
                "--workspace",
                str(workspace),
                "--max-runs",
                str(int(args.max_runs)),
                "--min-traces",
                str(int(args.min_traces)),
                "--min-samples",
                str(int(args.min_samples)),
            ]
            + (["--promote-if-pass"] if args.promote_if_pass else [])
            + ["--reason", str(args.reason)],
            cwd=workspace,
        )
    )

    steps.append(
        run_step(
            "router_shadow_eval",
            [
                args.python,
                str(tools_dir / "learning_router_shadow_eval.py"),
                "--workspace",
                str(workspace),
            ],
            cwd=workspace,
        )
    )

    active_after_a2z = read_active_candidate(registry_path)
    router_ok = bool(steps[-1].get("ok"))

    if not router_ok and active_before and active_after_a2z and active_after_a2z != active_before:
        rollback_step = run_step(
            "auto_rollback_to_incumbent",
            [
                args.python,
                str(tools_dir / "learning_rollback.py"),
                "--workspace",
                str(workspace),
                "--candidate-id",
                active_after_a2z,
                "--rollback-to",
                active_before,
                "--reason",
                "router-shadow-fail-auto-rollback",
            ],
            cwd=workspace,
        )
        steps.append(rollback_step)

        if rollback_step.get("ok"):
            steps.append(
                run_step(
                    "router_shadow_eval_post_rollback",
                    [
                        args.python,
                        str(tools_dir / "learning_router_shadow_eval.py"),
                        "--workspace",
                        str(workspace),
                    ],
                    cwd=workspace,
                )
            )
            router_ok = bool(steps[-1].get("ok"))

    if args.activate_router_if_pass and router_ok:
        steps.append(
            run_step(
                "route_mode_set_active",
                [
                    args.python,
                    str(tools_dir / "learning_route_mode_set.py"),
                    "--workspace",
                    str(workspace),
                    "--mode",
                    "active",
                    "--reason",
                    str(args.reason),
                    "--require-pass-for-active",
                ],
                cwd=workspace,
            )
        )

    steps.append(
        run_step(
            "done_done_report",
            [
                args.python,
                str(tools_dir / "learning_done_done_report.py"),
                "--workspace",
                str(workspace),
            ],
            cwd=workspace,
        )
    )

    steps.append(
        run_step(
            "learning_compare_report",
            [
                args.python,
                str(tools_dir / "learning_compare_report.py"),
                "--workspace",
                str(workspace),
            ],
            cwd=workspace,
        )
    )

    status = "PASS" if all(step.get("ok") for step in steps) else "FAIL"
    run_at = now_iso_utc()
    stamp = run_at.replace(":", "-")

    summary = {
        "runAt": run_at,
        "status": status,
        "workspace": str(workspace),
        "activeCandidateBefore": active_before,
        "activeCandidateAfter": read_active_candidate(registry_path),
        "steps": steps,
    }

    out_dir = workspace / "brain" / "_state" / "learning" / "done-done-pipeline"
    reports_dir = workspace / "brain" / "_state" / "reports"
    scratch_dir = workspace / "brain" / "scratch" / "openclaw" / "learning"

    latest_path = out_dir / "latest.json"
    batch_path = out_dir / f"learning-done-done-pipeline-{stamp}.json"
    report_path = reports_dir / f"learning-done-done-pipeline-{stamp}.json"
    digest_path = scratch_dir / f"learning-done-done-pipeline-{stamp[:10]}.md"

    write_json(latest_path, summary)
    write_json(batch_path, summary)
    write_json(report_path, summary)
    digest_path.parent.mkdir(parents=True, exist_ok=True)
    digest_path.write_text(markdown(summary), encoding="utf-8")

    print(
        json.dumps(
            {
                "status": status,
                "latestPath": str(latest_path),
                "reportPath": str(report_path),
                "digestPath": str(digest_path),
            },
            ensure_ascii=True,
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
