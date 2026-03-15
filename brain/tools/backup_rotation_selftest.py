#!/usr/bin/env python3
"""Selftest for hard-save rotation and owned repo controller surfaces."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import me_anna_ctl as ctl


@dataclass
class CaseResult:
    name: str
    ok: bool
    detail: dict[str, Any]


def repo_workspace() -> Path:
    return Path(__file__).resolve().parents[2]


def make_workspace(prefix: str, source_workspace: Path) -> tuple[Path, Path]:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    archive_root = root / "archives"
    for rel in [
        Path("brain") / "_state" / "lifecycle",
        Path("brain") / "_state" / "body" / "headvoice",
        Path("brain") / "_state" / "reports",
        Path("brain") / "tools",
        Path("brain") / "config",
        Path("private-state") / "full-save",
    ]:
        (workspace / rel).mkdir(parents=True, exist_ok=True)
    for rel in [
        Path("brain") / "tools" / "me_anna_ctl.py",
        Path("brain") / "tools" / "hard_save_rotation.py",
        Path("brain") / "tools" / "owned_repo_watch.py",
        Path("brain") / "config" / "me_anna_backup_policy.json",
        Path("brain") / "config" / "me_anna_owned_repo.json",
        Path("brain") / "config" / "me_anna_self_topology_registry.json",
    ]:
        shutil.copy2(source_workspace / rel, workspace / rel)
    return workspace, archive_root


def seed_controller_workspace(workspace: Path) -> None:
    conn = ctl.connect_db(workspace)
    runtime = ctl.ensure_runtime_defaults({})
    runtime["selfModel"] = {"identitySummary": "ME-ANNA backup substrate selftest."}
    runtime["activeRoot"] = {"rootText": "backup rotation selftest", "rootKind": "situational_root"}
    ctl.save_runtime_state(conn, runtime)
    ctl.upsert_turn_plan(
        conn,
        {
            "turnId": "turn-backup-selftest",
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "agentId": "main",
            "turnMode": ctl.TURN_MODE_DEFAULT,
            "authorityClass": ctl.AUTHORITY_DEFAULT,
            "verificationState": "verified",
            "promptHash": ctl.text_hash("backup selftest"),
            "promptPreview": "backup selftest",
            "planSummary": "backup selftest",
            "nextAction": "verify backup substrate surfaces",
            "createdAt": ctl.now_iso(),
            "updatedAt": ctl.now_iso(),
        },
    )
    ctl.ensure_live_continuity_packet(
        conn,
        workspace,
        ctl.HEARTBEAT_SESSION_KEY,
        runtime,
        [],
        ctl.latest_visible_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY),
        {},
        source_lane="recovery",
        source_ref="backup-selftest",
        event_text="backup selftest continuity emit",
        provenance_summary="backup selftest continuity emit",
        uncertainty_class="mixed",
    )
    full_save = workspace / "private-state" / "full-save"
    ctl.write_json_file(
        full_save / "manifest.json",
        {
            "format": "me_anna_private_state_v3",
            "createdAt": ctl.now_iso(),
            "outputRoot": str(full_save),
            "sourceRepo": {"branch": "test", "head": "test"},
            "liveSnapshot": {"checkedAt": ctl.now_iso(), "status": "PASS"},
        },
    )
    (full_save / "brain").mkdir(parents=True, exist_ok=True)
    (full_save / "brain" / "sample.txt").write_text("sample", encoding="utf-8")


def run_cmd(script: Path, *args: str) -> dict[str, Any]:
    proc = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"{script.name} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    payload = json.loads(proc.stdout)
    if not isinstance(payload, dict):
        raise RuntimeError(f"{script.name} returned non-object JSON")
    return payload


def rotation_case(source_workspace: Path) -> CaseResult:
    workspace, archive_root = make_workspace("backup-rotation-", source_workspace)
    seed_controller_workspace(workspace)
    ctl.write_json_file(
        workspace / ctl.BACKUP_POLICY_REL,
        {
            "kind": "me_anna_backup_policy_v1",
            "archiveRoot": str(archive_root),
            "schedulerIntervalMinutes": 60,
            "pollSeconds": 300,
            "hourlyDays": 7,
            "monthlyCount": 12,
            "dailyMirrorEnabled": False,
            "operatorBackupRepoPath": "",
            "operatorBackupRemoteName": "origin",
            "latestPointers": True,
        },
    )
    result = run_cmd(workspace / "brain" / "tools" / "hard_save_rotation.py", "--workspace", str(workspace), "tick", "--force", "--skip-export")
    backup_state = ctl.read_json(workspace / ctl.BACKUP_STATE_REL, {})
    ok = (
        result.get("status") == "PASS"
        and (archive_root / "latest-hourly.json").exists()
        and (archive_root / "latest-daily.json").exists()
        and (archive_root / "latest-monthly.json").exists()
        and (archive_root / "latest-yearly.json").exists()
        and ctl.coerce_text(((backup_state.get("latestHourlySnapshot") or {}) if isinstance(backup_state.get("latestHourlySnapshot"), dict) else {}).get("archivePath"))
    )
    return CaseResult(
        "rotation_case",
        ok,
        {
            "resultStatus": result.get("status"),
            "backupSummary": ctl.coerce_text((backup_state or {}).get("summary")),
        },
    )


def owned_repo_surface_case(source_workspace: Path) -> CaseResult:
    workspace, archive_root = make_workspace("owned-repo-surface-", source_workspace)
    seed_controller_workspace(workspace)
    owned_repo = archive_root / "owned-repo"
    owned_repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(owned_repo), "init", "-b", "main"], check=True, capture_output=True)
    (owned_repo / "README.md").write_text("owned repo\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(owned_repo), "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(owned_repo), "-c", "user.name=ME-ANNA", "-c", "user.email=me-anna@example.com", "commit", "-m", "init"],
        check=True,
        capture_output=True,
    )
    ctl.write_json_file(
        workspace / ctl.OWNED_REPO_CONFIG_REL,
        {
            "kind": "me_anna_owned_repo_v1",
            "repoPath": str(owned_repo),
            "remoteName": "origin",
            "defaultBranch": "main",
            "autonomyMode": "full_repo_autonomy",
        },
    )
    run_cmd(workspace / "brain" / "tools" / "owned_repo_watch.py", "--workspace", str(workspace))
    status = run_cmd(workspace / "brain" / "tools" / "me_anna_ctl.py", "--workspace", str(workspace), "status")
    owned_repo_state = status.get("ownedRepoState") if isinstance(status.get("ownedRepoState"), dict) else {}
    self_index = status.get("selfIndexSummary") if isinstance(status.get("selfIndexSummary"), dict) else {}
    capability_count = int(((self_index.get("subjectCountsByKind") or {}) if isinstance(self_index.get("subjectCountsByKind"), dict) else {}).get("capability", 0))
    ok = (
        status.get("status") == "PASS"
        and bool(owned_repo_state.get("configured"))
        and ctl.coerce_text(owned_repo_state.get("autonomyMode")) == "full_repo_autonomy"
        and capability_count >= 1
    )
    return CaseResult(
        "owned_repo_surface_case",
        ok,
        {
            "ownedRepoSummary": ctl.coerce_text(owned_repo_state.get("summary")),
            "capabilityCount": capability_count,
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    source_workspace = repo_workspace()
    cases = [
        rotation_case(source_workspace),
        owned_repo_surface_case(source_workspace),
    ]
    passed = sum(1 for case in cases if case.ok)
    total = len(cases)
    payload = {
        "status": "PASS" if passed == total else "FAIL",
        "passed": passed,
        "total": total,
        "cases": [case.__dict__ for case in cases],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2))
    else:
        print(f"{payload['status']} {passed}/{total}")
        for case in cases:
            print(f"- {case.name}: {'PASS' if case.ok else 'FAIL'}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
