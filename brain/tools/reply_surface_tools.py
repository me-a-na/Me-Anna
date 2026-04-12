#!/usr/bin/env python3
"""Reply-surface review, smoke, and deploy tools."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import legacy_surface_inventory


WORKSPACE_DEFAULT = Path(r"C:\OpenClaw Brain FastLane\workspace")
OPENCLAW_SRC_REL = Path("vendor") / "openclaw-src"
WORKSPACE_RUNTIME_REL = Path("vendor") / "openclaw-runtime" / "node_modules" / "openclaw"
LIVE_OPENCLAW_ROOT = Path(os.environ.get("APPDATA", r"C:\Users\Ceausexu\AppData\Roaming")) / "npm" / "node_modules" / "openclaw"
DEPLOY_STATE_REL = Path("brain") / "_state" / "lifecycle" / "reply-surface-deploy-state.json"
REGRESSION_MATRIX_REL = Path("brain") / "config" / "me_anna_reply_surface_regression_matrix.json"
LEGACY_SURFACE_STATE_REL = Path("brain") / "_state" / "lifecycle" / "legacy-surface-inventory-state.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reply surface tools")
    parser.add_argument("--workspace", default=str(WORKSPACE_DEFAULT))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("smoke")
    review = sub.add_parser("review")
    review.add_argument("--run-smoke", action="store_true")
    review.add_argument("--run-inventory", action="store_true")
    deploy = sub.add_parser("deploy")
    deploy.add_argument("--skip-restart", action="store_true")
    inventory_cmd = sub.add_parser("inventory")
    inventory_cmd.add_argument("--viewer-path", default="")
    inventory_cmd.add_argument("--no-persist", action="store_true")
    return parser.parse_args()


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def read_json(path: Path, fallback: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return fallback


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_path_list(paths: list[Path], root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths):
        rel = str(path.relative_to(root)).replace("\\", "/")
        digest.update(rel.encode("utf-8"))
        digest.update(hash_file(path).encode("ascii"))
    return digest.hexdigest()


def hash_directory(root: Path) -> str:
    if not root.exists():
        return ""
    files = [path for path in root.rglob("*") if path.is_file()]
    return hash_path_list(files, root)


def source_files(workspace: Path) -> list[Path]:
    return [
        workspace / Path("brain/tools/me_anna_ctl.py"),
        workspace / Path("brain/tools/legacy_surface_inventory.py"),
        workspace / Path("brain/tools/legacy_surface_inventory_selftest.py"),
        workspace / Path("brain/tools/codex_temporal_directive_harness_selftest.py"),
        workspace / Path("brain/tools/reply_surface_regression_selftest.py"),
        workspace / Path("brain/tools/backvoice_worker.py"),
        workspace / Path("brain/tools/backvoice_worker_selftest.py"),
        workspace / Path("brain/tools/backvoice-worker-guardian.ps1"),
        workspace / Path("brain/config/me_anna_reply_surface_regression_matrix.json"),
        workspace / Path("brain/config/me_anna_legacy_surface_catalog.json"),
        workspace / Path("brain/config/me_anna_backvoice_worker_policy.json"),
        workspace / Path("brain/config/windows_task_templates/openclaw-backvoice-worker-fastlane.task.xml"),
        workspace / Path("brain/config/me_anna_host_bootstrap_manifest.json"),
        workspace / Path(".openclaw/extensions/brain-autorecall/index.ts"),
        workspace / Path("vendor/openclaw-src/src/auto-reply/reply/normalize-reply.ts"),
        workspace / Path("vendor/openclaw-src/src/auto-reply/reply/normalize-reply.test.ts"),
        workspace / Path("vendor/openclaw-src/src/auto-reply/reply/agent-runner.ts"),
        workspace / Path("vendor/openclaw-src/src/auto-reply/reply/get-reply-run.ts"),
        workspace / Path("vendor/openclaw-src/src/agents/pi-embedded-runner/run/attempt.ts"),
        workspace / Path("vendor/openclaw-src/src/agents/pi-embedded-runner/run/types.ts"),
        workspace / Path("vendor/openclaw-src/src/agents/pi-embedded-runner/run.ts"),
        workspace / Path("vendor/openclaw-src/src/agents/pi-embedded-runner/types.ts"),
    ]


def run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return {
        "command": cmd,
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ok": proc.returncode == 0,
    }


def run_shell(command: str, cwd: Path) -> dict[str, Any]:
    return run(["cmd.exe", "/d", "/c", command], cwd)


def resolve_pnpm_command() -> list[str]:
    for candidate in ("pnpm.cmd", "pnpm"):
        resolved = shutil.which(candidate)
        if resolved:
            return [resolved]
    corepack = shutil.which("corepack.cmd") or shutil.which("corepack")
    if corepack:
        return [corepack, "pnpm"]
    raise FileNotFoundError("pnpm was not found in PATH")


def ensure_pnpm_shim() -> None:
    corepack = shutil.which("corepack.cmd") or shutil.which("corepack")
    if not corepack:
        return
    subprocess.run(
        [corepack, "enable"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def smoke(workspace: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    python = sys.executable
    tool_dir = workspace / "brain" / "tools"
    ensure_pnpm_shim()
    commands = [
        ("reply_surface_regression_selftest", [python, str(tool_dir / "reply_surface_regression_selftest.py")], tool_dir),
        ("legacy_surface_inventory_selftest", [python, str(tool_dir / "legacy_surface_inventory_selftest.py")], tool_dir),
        ("auth_profile_lock_selftest", [python, str(tool_dir / "auth_profile_lock_selftest.py")], tool_dir),
        ("backvoice_drain_selftest", [python, str(tool_dir / "backvoice_drain_selftest.py")], tool_dir),
        ("backvoice_worker_selftest", [python, str(tool_dir / "backvoice_worker_selftest.py")], tool_dir),
        ("learning_11d_selftest", [python, str(tool_dir / "learning_11d_selftest.py")], tool_dir),
        ("outbound_action_selftest", [python, str(tool_dir / "outbound_action_selftest.py")], tool_dir),
        ("temporal_control_selftest", [python, str(tool_dir / "temporal_control_selftest.py")], tool_dir),
        ("operator_truth_reconciliation_selftest", [python, str(tool_dir / "operator_truth_reconciliation_selftest.py")], tool_dir),
        ("docs_dependency_map_selftest", [python, str(tool_dir / "docs_dependency_map_selftest.py")], tool_dir),
        ("codex_temporal_directive_harness_selftest", [python, str(tool_dir / "codex_temporal_directive_harness_selftest.py")], tool_dir),
        ("mutation_execution_authority_selftest", [python, str(tool_dir / "mutation_execution_authority_selftest.py")], tool_dir),
        ("operator_directive_contract_selftest", [python, str(tool_dir / "operator_directive_contract_selftest.py")], tool_dir),
        ("semantic_consult_active_selftest", [python, str(tool_dir / "semantic_consult_active_selftest.py")], tool_dir),
        ("ordinary_turn_inner_consult_selftest", [python, str(tool_dir / "ordinary_turn_inner_consult_selftest.py")], tool_dir),
        ("organism_contract_selftest", [python, str(tool_dir / "organism_contract_selftest.py")], tool_dir),
    ]
    for name, cmd, cwd in commands:
        result = run(cmd, cwd)
        checks.append({"name": name, **result})
        if not result["ok"]:
            return {
                "status": "FAIL",
                "passed": False,
                "checks": checks,
                "reason": f"{name} failed",
                "ranAt": now_iso(),
            }

    pnpm = resolve_pnpm_command()
    vitest_result = run(
        [
            *pnpm,
            "vitest",
            "run",
            "src/auto-reply/reply/normalize-reply.test.ts",
        ],
        workspace / OPENCLAW_SRC_REL,
    )
    checks.append({"name": "openclaw_normalize_reply_vitest", **vitest_result})
    return {
        "status": "PASS" if vitest_result["ok"] else "FAIL",
        "passed": bool(vitest_result["ok"]),
        "checks": checks,
        "reason": "" if vitest_result["ok"] else "openclaw normalize-reply vitest failed",
        "ranAt": now_iso(),
    }


def review(workspace: Path, *, run_smoke: bool, run_inventory: bool) -> dict[str, Any]:
    state_path = workspace / DEPLOY_STATE_REL
    state = read_json(state_path, {})
    src_fp = hash_path_list([path for path in source_files(workspace) if path.exists()], workspace)
    built_root = workspace / OPENCLAW_SRC_REL / "dist"
    workspace_runtime_root = workspace / WORKSPACE_RUNTIME_REL / "dist"
    live_root = LIVE_OPENCLAW_ROOT / "dist"
    built_fp = hash_directory(built_root)
    workspace_runtime_fp = hash_directory(workspace_runtime_root)
    live_fp = hash_directory(live_root)
    smoke_result = smoke(workspace) if run_smoke else None
    inventory_result = legacy_surface_inventory.build_inventory(workspace, persist=False) if run_inventory else read_json(workspace / LEGACY_SURFACE_STATE_REL, {})
    last_smoke_passed = bool(smoke_result["passed"]) if isinstance(smoke_result, dict) else bool(state.get("lastSmokePassed"))
    return {
        "status": "PASS",
        "sourceFingerprint": src_fp,
        "builtFingerprint": built_fp,
        "workspaceRuntimeFingerprint": workspace_runtime_fp,
        "liveBundleFingerprint": live_fp,
        "builtFromSourceFingerprint": str(state.get("builtFromSourceFingerprint") or ""),
        "sourceBuildInSync": bool(src_fp) and src_fp == str(state.get("builtFromSourceFingerprint") or ""),
        "builtWorkspaceRuntimeInSync": bool(built_fp) and built_fp == workspace_runtime_fp,
        "builtLiveInSync": bool(built_fp) and built_fp == live_fp,
        "lastSmokePassed": last_smoke_passed,
        "lastSmokeAt": smoke_result.get("ranAt") if isinstance(smoke_result, dict) else str(state.get("lastSmokeAt") or ""),
        "lastSmokeReason": smoke_result.get("reason") if isinstance(smoke_result, dict) else str(state.get("lastSmokeReason") or ""),
        "lastBlockedReason": str(state.get("lastBlockedReason") or ""),
        "statePath": str(state_path),
        "smoke": smoke_result or {},
        "legacyInventory": inventory_result if isinstance(inventory_result, dict) else {},
    }


def mirror_directory(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    source_files = {path.relative_to(source) for path in source.rglob("*") if path.is_file()}
    target_files = {path.relative_to(target) for path in target.rglob("*") if path.is_file()}
    for rel in sorted(target_files - source_files, reverse=True):
        try:
            (target / rel).unlink()
        except FileNotFoundError:
            pass
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        destination = target / rel
        if path.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)


def gateway_restart(workspace: Path) -> dict[str, Any]:
    script = workspace / "brain" / "tools" / "gateway-handoff-visible.ps1"
    result = run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            "-Profile",
            "fastlane",
        ],
        workspace,
    )
    guardian_state = read_json(workspace / "brain" / "_state" / "lifecycle" / "gateway-port-guardian-state.json", {})
    return {
        "request": result,
        "guardianState": guardian_state if isinstance(guardian_state, dict) else {},
    }


def deploy(workspace: Path, *, skip_restart: bool) -> dict[str, Any]:
    state_path = workspace / DEPLOY_STATE_REL
    openclaw_root = workspace / OPENCLAW_SRC_REL
    built_dist = openclaw_root / "dist"
    workspace_runtime_dist = workspace / WORKSPACE_RUNTIME_REL / "dist"
    live_dist = LIVE_OPENCLAW_ROOT / "dist"
    state = read_json(state_path, {})
    src_fp = hash_path_list([path for path in source_files(workspace) if path.exists()], workspace)
    try:
        ensure_pnpm_shim()
        pnpm = resolve_pnpm_command()
    except FileNotFoundError as exc:
        blocked = {
            **state,
            "available": True,
            "sourceFingerprint": src_fp,
            "lastBlockedReason": str(exc),
            "lastUpdatedAt": now_iso(),
        }
        write_json(state_path, blocked)
        return {"status": "FAIL", "reason": str(exc), "statePath": str(state_path)}

    build_result = run([*pnpm, "build"], openclaw_root)
    stdout_stderr = f"{build_result.get('stdout', '')}\n{build_result.get('stderr', '')}"
    if not build_result["ok"] and "'bash' is not recognized" in stdout_stderr:
        build_result = run_shell(
            "pnpm exec tsdown && node --import tsx scripts/copy-hook-metadata.ts && node --import tsx scripts/write-build-info.ts && node --import tsx scripts/write-cli-compat.ts",
            openclaw_root,
        )
    if not build_result["ok"]:
        blocked = {
            **state,
            "available": True,
            "sourceFingerprint": src_fp,
            "lastBlockedReason": "build_failed",
            "lastUpdatedAt": now_iso(),
        }
        write_json(state_path, blocked)
        return {"status": "FAIL", "reason": "build_failed", "build": build_result, "statePath": str(state_path)}

    mirror_directory(built_dist, workspace_runtime_dist)
    mirror_directory(built_dist, live_dist)

    built_fp = hash_directory(built_dist)
    workspace_runtime_fp = hash_directory(workspace_runtime_dist)
    live_fp = hash_directory(live_dist)
    smoke_result = smoke(workspace)
    source_build_in_sync = bool(src_fp) and bool(built_fp)
    built_workspace_in_sync = bool(built_fp) and built_fp == workspace_runtime_fp
    built_live_in_sync = bool(built_fp) and built_fp == live_fp
    passed = source_build_in_sync and built_workspace_in_sync and built_live_in_sync and bool(smoke_result.get("passed"))

    state_payload = {
        "kind": "me_anna_reply_surface_deploy_state_v1",
        "available": True,
        "sourceFingerprint": src_fp,
        "builtFromSourceFingerprint": src_fp if passed else str(state.get("builtFromSourceFingerprint") or ""),
        "builtFingerprint": built_fp,
        "workspaceRuntimeFingerprint": workspace_runtime_fp,
        "liveBundleFingerprint": live_fp,
        "sourceBuildInSync": source_build_in_sync,
        "builtWorkspaceRuntimeInSync": built_workspace_in_sync,
        "builtLiveInSync": built_live_in_sync,
        "lastSmokePassed": bool(smoke_result.get("passed")),
        "lastSmokeAt": str(smoke_result.get("ranAt") or ""),
        "lastSmokeReason": str(smoke_result.get("reason") or ""),
        "lastBlockedReason": "" if passed else ("smoke_failed" if not smoke_result.get("passed") else "sync_failed"),
        "lastDeployedAt": str(state.get("lastDeployedAt") or ""),
        "lastDeployedGatewayPid": int(state.get("lastDeployedGatewayPid") or 0),
        "lastDeployedGatewayStartedAt": str(state.get("lastDeployedGatewayStartedAt") or ""),
        "statePath": str(DEPLOY_STATE_REL).replace("\\", "/"),
        "lastUpdatedAt": now_iso(),
    }

    restart_result: dict[str, Any] = {}
    if passed and not skip_restart:
        restart_result = gateway_restart(workspace)
        guardian_state = restart_result.get("guardianState") if isinstance(restart_result.get("guardianState"), dict) else {}
        port_owner = guardian_state.get("portOwner") if isinstance(guardian_state.get("portOwner"), dict) else {}
        state_payload["lastDeployedAt"] = now_iso()
        state_payload["lastDeployedGatewayPid"] = int(port_owner.get("processId") or 0)
        state_payload["lastDeployedGatewayStartedAt"] = str(port_owner.get("processStart") or "")

    write_json(state_path, state_payload)
    return {
        "status": "PASS" if passed else "FAIL",
        "reason": "" if passed else state_payload["lastBlockedReason"],
        "statePath": str(state_path),
        "build": build_result,
        "smoke": smoke_result,
        "restart": restart_result,
        "replySurfaceDeployState": state_payload,
    }


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace).resolve()
    if args.command == "smoke":
        result = smoke(workspace)
    elif args.command == "review":
        result = review(workspace, run_smoke=bool(args.run_smoke), run_inventory=bool(args.run_inventory))
    elif args.command == "inventory":
        viewer_path = Path(args.viewer_path).resolve() if str(args.viewer_path or "").strip() else None
        result = legacy_surface_inventory.build_inventory(workspace, viewer_path=viewer_path, persist=not bool(args.no_persist))
    else:
        result = deploy(workspace, skip_restart=bool(args.skip_restart))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if str(result.get("status")).upper() == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
