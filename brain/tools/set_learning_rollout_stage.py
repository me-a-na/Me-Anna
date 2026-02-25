#!/usr/bin/env python3
"""Set and pin ME-ANNA learning rollout stage (shadow/canary10/canary50/active100)."""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any


STAGE_MAP = {
    "shadow": {"policyStage": "shadow", "canaryPercent": 10},
    "canary10": {"policyStage": "canary", "canaryPercent": 10},
    "canary50": {"policyStage": "canary", "canaryPercent": 50},
    "active100": {"policyStage": "active", "canaryPercent": 100},
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Set learning rollout stage")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace root containing brain/_state/policy-tuner.json",
    )
    parser.add_argument(
        "--stage",
        choices=sorted(STAGE_MAP.keys()),
        default="shadow",
        help="Target rollout stage",
    )
    parser.add_argument(
        "--profile",
        default="fastlane",
        help="OpenClaw profile used for config updates",
    )
    parser.add_argument(
        "--openclaw-cmd",
        default="openclaw.cmd",
        help="OpenClaw CLI executable",
    )
    parser.add_argument(
        "--pin-promote-runs",
        type=int,
        default=300,
        help="Pin shadow->canary and canary->active promote windows to this value",
    )
    parser.add_argument(
        "--clear-cooldown",
        action="store_true",
        help="Clear rollback cooldown when forcing stage",
    )
    parser.add_argument(
        "--restart-gateway",
        action="store_true",
        help="Restart profile gateway after applying config",
    )
    return parser.parse_args()


def run_cmd(command: list[str], cwd: pathlib.Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def base_cmd(openclaw_cmd: str, profile: str) -> list[str]:
    cmd = [openclaw_cmd]
    if profile.strip():
        cmd.extend(["--profile", profile.strip()])
    return cmd


def set_config_json(cwd: pathlib.Path, openclaw_cmd: str, profile: str, key: str, value: Any) -> tuple[bool, str]:
    cmd = base_cmd(openclaw_cmd, profile) + ["config", "set", "--json", key, json.dumps(value, ensure_ascii=True)]
    proc = run_cmd(cmd, cwd)
    ok = proc.returncode == 0
    detail = (proc.stdout or proc.stderr or "").strip()
    return ok, detail


def load_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    if isinstance(data, dict):
        return data
    return {}


def normalize_policy_state(raw: dict[str, Any]) -> dict[str, Any]:
    now = now_iso()
    out = dict(raw)
    out["version"] = 1
    out.setdefault("updatedAt", now)
    out.setdefault("stage", "shadow")
    out.setdefault("baselineThresholds", {"suggestAfter": 1, "preflightAfter": 2, "enforceAfter": 4})
    out.setdefault("candidateThresholds", dict(out["baselineThresholds"]))
    out.setdefault("activeThresholds", dict(out["baselineThresholds"]))
    out.setdefault("canaryPercent", 20)
    if not isinstance(out.get("history"), list):
        out["history"] = []
    out.setdefault("recommendation", None)
    out.setdefault("rollbackCooldownUntil", None)
    out.setdefault("lastDecision", "operator-force-stage:init")
    out.setdefault("lastDecisionAt", now)
    if not isinstance(out.get("kpi"), dict):
        out["kpi"] = {
            "totalNegativeEvents": 0,
            "recurrentNegativeEvents": 0,
            "interventions": 0,
            "interventionsResolved": 0,
            "preventedRepeats": 0,
            "estimatedTokenSavings": 0,
            "seenNegativeAt": {},
            "pendingInterventions": {},
        }
    return out


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace)
    if not workspace.exists():
        print(json.dumps({"status": "ERROR", "error": f"workspace missing: {workspace}"}, ensure_ascii=True))
        return 2

    stage_cfg = STAGE_MAP[args.stage]
    policy_stage = str(stage_cfg["policyStage"])
    canary_percent = int(stage_cfg["canaryPercent"])
    pin_promote_runs = int(max(6, min(300, args.pin_promote_runs)))

    config_results: list[dict[str, Any]] = []

    enable_cmd = base_cmd(args.openclaw_cmd, args.profile) + ["plugins", "enable", "brain-autorecall"]
    enable_proc = run_cmd(enable_cmd, workspace)
    config_results.append(
        {
            "key": "plugins.entries.brain-autorecall.enabled",
            "ok": bool(enable_proc.returncode == 0),
            "detail": (enable_proc.stdout or enable_proc.stderr or "").strip(),
        }
    )

    for key, value in (
        ("plugins.entries.brain-autorecall.config.autoTuneEnabled", True),
        ("plugins.entries.brain-autorecall.config.autoTuneCanaryPercent", canary_percent),
        ("plugins.entries.brain-autorecall.config.autoTuneShadowToCanaryRuns", pin_promote_runs),
        ("plugins.entries.brain-autorecall.config.autoTuneCanaryToActiveRuns", pin_promote_runs),
        ("plugins.entries.brain-autorecall.config.runLogEnabled", True),
    ):
        ok, detail = set_config_json(workspace, args.openclaw_cmd, args.profile, key, value)
        config_results.append({"key": key, "ok": ok, "value": value, "detail": detail})

    policy_dir = workspace / "brain" / "_state"
    policy_dir.mkdir(parents=True, exist_ok=True)
    policy_path = policy_dir / "policy-tuner.json"
    backup_path = None
    if policy_path.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup_path = policy_dir / f"policy-tuner.backup-{stamp}.json"
        shutil.copy2(policy_path, backup_path)

    state = normalize_policy_state(load_json(policy_path))
    state["stage"] = policy_stage
    state["canaryPercent"] = canary_percent
    state["updatedAt"] = now_iso()
    state["lastDecision"] = f"operator-force-stage:{args.stage}"
    state["lastDecisionAt"] = state["updatedAt"]
    if args.clear_cooldown:
        state["rollbackCooldownUntil"] = None

    policy_path.write_text(json.dumps(state, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    gateway_restart = {"requested": bool(args.restart_gateway), "ok": True, "detail": ""}
    if args.restart_gateway:
        restart_cmd = base_cmd(args.openclaw_cmd, args.profile) + ["gateway", "restart"]
        proc = run_cmd(restart_cmd, workspace)
        gateway_restart["ok"] = bool(proc.returncode == 0)
        gateway_restart["detail"] = (proc.stdout or proc.stderr or "").strip()

    overall_ok = all(bool(item.get("ok")) for item in config_results) and bool(gateway_restart["ok"])
    payload = {
        "status": "PASS" if overall_ok else "WARN",
        "workspace": str(workspace),
        "profile": args.profile,
        "stage": args.stage,
        "policyStage": policy_stage,
        "canaryPercent": canary_percent,
        "pinPromoteRuns": pin_promote_runs,
        "clearCooldown": bool(args.clear_cooldown),
        "policyStatePath": str(policy_path),
        "policyStateBackupPath": str(backup_path) if backup_path else "",
        "configResults": config_results,
        "gatewayRestart": gateway_restart,
    }
    print(json.dumps(payload, ensure_ascii=True))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
