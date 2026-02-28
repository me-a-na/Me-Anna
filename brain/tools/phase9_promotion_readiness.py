#!/usr/bin/env python3
"""Run fastlane Phase-9 promotion-readiness checks and emit one verdict."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

from gate_failure_reporter import attach, emit_stderr


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Phase-9 fastlane promotion-readiness checks")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace root containing brain/_state/runs",
    )
    parser.add_argument(
        "--tail-modern",
        type=int,
        default=8,
        help="Tail window of modern contracted rows for policy tuner eval",
    )
    parser.add_argument(
        "--min-modern-runs",
        type=int,
        default=8,
        help="Minimum modern contracted rows required for policy tuner eval",
    )
    return parser.parse_args()


def run_check(command: list[str], workdir: pathlib.Path) -> dict[str, Any]:
    proc = subprocess.run(
        command,
        cwd=str(workdir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
    parsed_objects: list[dict[str, Any]] = []
    for line in lines:
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            parsed_objects.append(obj)

    status = "FAIL"
    if parsed_objects:
        for obj in reversed(parsed_objects):
            raw = obj.get("status")
            if isinstance(raw, str) and raw.strip():
                status = raw.strip().upper()
                break
    if proc.returncode == 0 and status not in {"PASS", "FAIL"}:
        status = "PASS"
    if proc.returncode != 0 and status not in {"PASS", "FAIL"}:
        status = "FAIL"

    return {
        "status": status,
        "returnCode": int(proc.returncode),
        "stdoutLines": lines[-12:],
        "stderrTail": (proc.stderr or "")[-400:],
    }


def count_modern_rows(workspace: pathlib.Path) -> int:
    run_dir = workspace / "brain" / "_state" / "runs"
    rows = 0
    for path in sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            actions = row.get("actions") or {}
            if int(actions.get("autoTuneCreditContractVersion") or 0) > 0:
                rows += 1
    return rows


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        payload = attach(
            {"status": "ERROR", "error": f"workspace missing: {workspace}"},
            check="phase9_promotion_readiness",
            failures=[f"workspace missing: {workspace}"],
            remediation=[
                "Use --workspace pointing to the fastlane workspace root.",
                "Rerun phase9_promotion_readiness.py.",
            ],
        )
        emit_stderr(payload["escalation"])
        print(json.dumps(payload, ensure_ascii=True))
        return 2

    tools_dir = workspace / "brain" / "tools"
    checks: dict[str, dict[str, Any]] = {}

    checks["policyTunerEval"] = run_check(
        [
            sys.executable,
            str(tools_dir / "policy_tuner_eval_suite.py"),
            "--workspace",
            str(workspace),
            "--tail-modern",
            str(int(args.tail_modern)),
            "--min-runs",
            str(int(args.min_modern_runs)),
        ],
        workspace,
    )

    checks["structuralMatrix"] = run_check(
        [
            sys.executable,
            str(tools_dir / "sqlite_structural_matrix.py"),
            "--workspace",
            str(workspace),
            "--allow-fallback",
        ],
        workspace,
    )

    checks["continuityMatrixShadow"] = run_check(
        [
            sys.executable,
            str(tools_dir / "sqlite_continuity_matrix.py"),
            "--workspace",
            str(workspace),
            "--min-overlap",
            "0",
            "--allow-fallback",
        ],
        workspace,
    )

    modern_rows = count_modern_rows(workspace)
    overall_status = "PASS" if all(v.get("status") == "PASS" for v in checks.values()) else "FAIL"
    payload = {
        "status": overall_status,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "workspace": str(workspace),
        "modernContractRows": modern_rows,
        "checks": checks,
        "nextIfPass": {
            "goal": "advance mission after readiness pass",
            "steps": [
                "Execute one bounded mission increment (body/awareness latency or sensing breadth).",
                "Run validation floor (py_compile + body_hardening_report + continuity gate).",
                "Record evidence and commit before next increment.",
            ],
        },
        "nextIfFail": {
            "goal": "fail-closed remediation",
            "steps": [
                "Fix first failing sub-check from checks output.",
                "Rerun phase9_promotion_readiness.py.",
                "When PASS, rerun full strict gate pack.",
            ],
        },
    }
    if overall_status != "PASS":
        failing_checks = [name for name, result in checks.items() if str(result.get("status") or "") != "PASS"]
        failures = [f"{name} returned {checks[name].get('status')}" for name in failing_checks]
        payload = attach(
            payload,
            check="phase9_promotion_readiness",
            failures=failures,
            remediation=[
                "Fix the first failing sub-check in checks output.",
                "Rerun phase9_promotion_readiness.py after the targeted fix.",
                "When PASS, rerun full strict gate pack.",
            ],
        )
        emit_stderr(payload["escalation"])
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if overall_status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
