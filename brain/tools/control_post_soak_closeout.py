#!/usr/bin/env python3
"""Run post-soak control closeout checks and emit a single PASS/FAIL result."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run post-soak control closeout checks")
    parser.add_argument(
        "--control-workspace",
        default=r"C:\OpenClaw Brain\workspace",
        help="Control workspace root",
    )
    parser.add_argument(
        "--tools-workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace containing helper check scripts",
    )
    parser.add_argument(
        "--stage",
        default="active",
        choices=["shadow", "canary", "active"],
        help="Stage passed to continuity gate report",
    )
    parser.add_argument(
        "--prompt-token",
        default="",
        help="Optional token for fresh sovereignty drill validation",
    )
    parser.add_argument(
        "--max-gap-rows",
        type=int,
        default=20,
        help="Maximum row gap for sovereignty drill pairing",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="Write JSON report under tools-workspace/brain/_state/reports",
    )
    return parser.parse_args()


def run_check(cmd: list[str], cwd: pathlib.Path) -> dict[str, Any]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
    parsed: list[dict[str, Any]] = []
    for line in lines:
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            parsed.append(obj)

    status = "FAIL"
    if parsed:
        for obj in reversed(parsed):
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
        "stderrTail": (proc.stderr or "")[-500:],
    }


def main() -> int:
    args = parse_args()
    control_workspace = pathlib.Path(args.control_workspace)
    tools_workspace = pathlib.Path(args.tools_workspace)

    if not control_workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"control workspace missing: {control_workspace}"}, ensure_ascii=True))
        return 2
    if not tools_workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"tools workspace missing: {tools_workspace}"}, ensure_ascii=True))
        return 2

    control_tools = control_workspace / "brain" / "tools"
    fastlane_tools = tools_workspace / "brain" / "tools"

    continuity_script = control_tools / "continuity_stage_gate_report.py"
    if not continuity_script.exists():
        continuity_script = fastlane_tools / "continuity_stage_gate_report.py"

    checks: dict[str, dict[str, Any]] = {}

    checks["continuityGate"] = run_check(
        [
            sys.executable,
            str(continuity_script),
            "--workspace",
            str(control_workspace),
            "--stage",
            args.stage,
        ],
        control_workspace,
    )

    checks["sqliteIntegrity"] = run_check(
        [
            sys.executable,
            str(fastlane_tools / "sqlite_integrity_check.py"),
            "--workspace",
            str(control_workspace),
            "--include-counts",
        ],
        tools_workspace,
    )

    sovereignty_cmd = [
        sys.executable,
        str(fastlane_tools / "sqlite_sovereignty_drill.py"),
        "--workspace",
        str(control_workspace),
        "--surface",
        "both",
        "--max-gap-rows",
        str(int(args.max_gap_rows)),
    ]
    if args.prompt_token.strip():
        sovereignty_cmd.extend(["--prompt-token", args.prompt_token.strip()])

    checks["sovereigntyDrill"] = run_check(sovereignty_cmd, tools_workspace)

    status = "PASS" if all(check.get("status") == "PASS" for check in checks.values()) else "FAIL"
    payload = {
        "status": status,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "controlWorkspace": str(control_workspace),
        "toolsWorkspace": str(tools_workspace),
        "stage": args.stage,
        "promptToken": args.prompt_token,
        "checks": checks,
    }

    if args.write_report:
        reports = tools_workspace / "brain" / "_state" / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = reports / f"control-post-soak-closeout-{stamp}.json"
        path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        payload["reportPath"] = str(path)

    print(json.dumps(payload, ensure_ascii=True))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
