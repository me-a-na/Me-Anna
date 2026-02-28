#!/usr/bin/env python3
"""Evaluate Phase-8 auto-tuner credit-contract invariants from run logs."""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
from typing import Any

from gate_failure_reporter import attach, emit_stderr


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate policy-tuner credit-contract invariants")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace root containing brain/_state/runs",
    )
    parser.add_argument(
        "--expected-contract-version",
        type=int,
        default=1,
        help="Expected auto-tune credit contract version",
    )
    parser.add_argument(
        "--max-net-diff",
        type=float,
        default=0.0001,
        help="Maximum allowed absolute diff for net=success-inhibitory checks",
    )
    parser.add_argument(
        "--min-runs",
        type=int,
        default=8,
        help="Minimum number of auto-tune rows required",
    )
    parser.add_argument(
        "--tail-modern",
        type=int,
        default=0,
        help="If >0, evaluate only the most recent N modern (contracted) rows",
    )
    return parser.parse_args()


def load_run_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    run_dir = workspace / "brain" / "_state" / "runs"
    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    rows: list[dict[str, Any]] = []
    for file in files:
        for line in file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def to_float(value: Any, fallback: float = 0.0) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return fallback
    if out != out or out in (float("inf"), float("-inf")):
        return fallback
    return out


def validate(rows: list[dict[str, Any]], args: argparse.Namespace) -> tuple[list[str], dict[str, Any]]:
    failures: list[str] = []
    checked = 0
    legacy_skipped = 0
    rollback_rows = 0
    credit_contract_versions: dict[str, int] = {}
    net_diffs: list[float] = []
    shadow_net_diffs: list[float] = []
    modern_rows: list[tuple[dict[str, Any], int]] = []

    for row in rows:
        actions = row.get("actions") or {}
        if actions.get("autoTuneEnabled") is not True:
            continue

        version = int(actions.get("autoTuneCreditContractVersion") or 0)
        if version <= 0:
            legacy_skipped += 1
            continue

        modern_rows.append((row, version))

    available_modern = len(modern_rows)
    if args.tail_modern > 0 and len(modern_rows) > args.tail_modern:
        modern_rows = modern_rows[-args.tail_modern :]

    for row, version in modern_rows:
        actions = row.get("actions") or {}

        checked += 1
        credit_contract_versions[str(version)] = credit_contract_versions.get(str(version), 0) + 1
        if version != args.expected_contract_version:
            failures.append(
                f"{row.get('at')}: contract version {version} != expected {args.expected_contract_version}"
            )

        success_credit = to_float(actions.get("autoTuneSuccessCreditThisRun"))
        inhibitory_credit = to_float(actions.get("autoTuneInhibitoryCreditThisRun"))
        net_credit = to_float(actions.get("autoTuneNetCreditThisRun"))
        net_diff = abs((success_credit - inhibitory_credit) - net_credit)
        net_diffs.append(net_diff)
        if net_diff > args.max_net_diff:
            failures.append(f"{row.get('at')}: run net-credit diff {net_diff:.6f} > {args.max_net_diff}")

        shadow_success = to_float(actions.get("autoTuneShadowSuccessCreditWindow"))
        shadow_inhibitory = to_float(actions.get("autoTuneShadowInhibitoryCreditWindow"))
        shadow_net = to_float(actions.get("autoTuneShadowNetCreditWindow"))
        shadow_diff = abs((shadow_success - shadow_inhibitory) - shadow_net)
        shadow_net_diffs.append(shadow_diff)
        if shadow_diff > args.max_net_diff:
            failures.append(f"{row.get('at')}: shadow net-credit diff {shadow_diff:.6f} > {args.max_net_diff}")

        decision = str(actions.get("autoTuneDecision") or "")
        rollback = actions.get("autoTuneRollbackTriggered") is True
        if rollback:
            rollback_rows += 1
            if not decision.startswith("rollback-canary("):
                failures.append(f"{row.get('at')}: rollbackTriggered true but decision='{decision}'")
            if "creditDelta=" not in decision:
                failures.append(f"{row.get('at')}: rollback decision missing creditDelta signal")

    if checked < args.min_runs:
        failures.append(f"checked runs {checked} < min-runs {args.min_runs}")

    summary = {
        "tailModern": int(args.tail_modern),
        "availableModernRuns": available_modern,
        "checkedRuns": checked,
        "legacySkippedRuns": legacy_skipped,
        "rollbackRuns": rollback_rows,
        "contractVersionCounts": credit_contract_versions,
        "runNetDiffMax": round(max(net_diffs), 6) if net_diffs else 0,
        "runNetDiffAvg": round(statistics.mean(net_diffs), 6) if net_diffs else 0,
        "shadowNetDiffMax": round(max(shadow_net_diffs), 6) if shadow_net_diffs else 0,
        "shadowNetDiffAvg": round(statistics.mean(shadow_net_diffs), 6) if shadow_net_diffs else 0,
    }
    return failures, summary


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        payload = attach(
            {"status": "ERROR", "error": f"workspace missing: {workspace}"},
            check="policy_tuner_eval_suite",
            failures=[f"workspace missing: {workspace}"],
            remediation=[
                "Use --workspace pointing to the fastlane workspace root.",
                "Rerun policy_tuner_eval_suite.py with the same thresholds.",
            ],
        )
        emit_stderr(payload["escalation"])
        print(json.dumps(payload, ensure_ascii=True))
        return 2

    rows = load_run_rows(workspace)
    failures, summary = validate(rows, args)
    status = "PASS" if not failures else "FAIL"
    payload = {"status": status, "summary": summary}
    if failures:
        payload["failures"] = failures
        payload = attach(
            payload,
            check="policy_tuner_eval_suite",
            failures=failures,
            remediation=[
                "Inspect failing invariant rows from run logs under brain/_state/runs.",
                "Fix contract/version/net-credit mismatch in the smallest failing slice.",
                "Rerun policy_tuner_eval_suite.py and then rerun full strict gate pack.",
            ],
        )
        emit_stderr(payload["escalation"])
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
