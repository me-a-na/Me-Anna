#!/usr/bin/env python3
"""Refresh ME-ANNA owned-repo state."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import me_anna_ctl as ctl


def git_text(repo: Path, *args: str) -> tuple[int, str]:
    return ctl.git_command_text(repo, *args)


def repo_state(workspace: Path) -> dict:
    config = ctl.load_owned_repo_config(workspace)
    repo_path_text = ctl.coerce_text(config.get("repoPathResolved")) or ctl.coerce_text(config.get("repoPath"))
    repo_path = ctl.resolve_user_scoped_path(repo_path_text) if repo_path_text else Path()
    payload: dict[str, object] = {
        "kind": "me_anna_owned_repo_state_v1",
        "available": bool(repo_path_text),
        "configured": bool(repo_path_text),
        "repoPath": str(repo_path) if repo_path_text else "",
        "autonomyMode": ctl.coerce_text(config.get("autonomyMode")) or "full_repo_autonomy",
        "remoteName": ctl.coerce_text(config.get("remoteName")) or "origin",
        "defaultBranch": ctl.coerce_text(config.get("defaultBranch")) or "main",
        "remoteUrl": "",
        "headBranch": "",
        "headCommit": "",
        "dirty": False,
        "dirtyCount": 0,
        "authState": "unconfigured" if not repo_path_text else "unknown",
        "remoteReachability": "unconfigured" if not repo_path_text else "unknown",
        "lastFetchOrPullAt": "",
        "lastKnownPushAt": "",
        "statePath": str(ctl.OWNED_REPO_STATE_REL),
        "lastUpdatedAt": ctl.now_iso(),
    }
    previous = ctl.read_json(workspace / ctl.OWNED_REPO_STATE_REL, {})
    if isinstance(previous, dict):
        payload["lastKnownPushAt"] = ctl.coerce_text(previous.get("lastKnownPushAt"))
    if not repo_path_text:
        payload["summary"] = "Owned ME-ANNA repo is not configured yet."
        return ctl.normalize_owned_repo_state(payload)
    if not repo_path.exists():
        payload["authState"] = "unconfigured"
        payload["remoteReachability"] = "missing_local_repo"
        payload["summary"] = "Owned ME-ANNA repo path is configured but does not exist locally."
        return ctl.normalize_owned_repo_state(payload)
    code, _ = git_text(repo_path, "rev-parse", "--is-inside-work-tree")
    if code != 0:
        payload["authState"] = "unknown"
        payload["remoteReachability"] = "not_git_repo"
        payload["summary"] = "Owned ME-ANNA repo path exists but is not a Git working tree."
        return ctl.normalize_owned_repo_state(payload)

    branch_code, branch_text = git_text(repo_path, "rev-parse", "--abbrev-ref", "HEAD")
    head_code, head_text = git_text(repo_path, "rev-parse", "HEAD")
    remote_name = ctl.coerce_text(payload.get("remoteName")) or "origin"
    remote_url_code, remote_url_text = git_text(repo_path, "remote", "get-url", remote_name)
    status_code, status_text = git_text(repo_path, "status", "--short")
    default_branch = ctl.coerce_text(payload.get("defaultBranch"))
    symbolic_code, symbolic_text = git_text(repo_path, "symbolic-ref", f"refs/remotes/{remote_name}/HEAD")
    if symbolic_code == 0 and "/" in symbolic_text:
        default_branch = symbolic_text.rsplit("/", 1)[-1]
    fetch_head = repo_path / ".git" / "FETCH_HEAD"
    if fetch_head.exists():
        payload["lastFetchOrPullAt"] = datetime.fromtimestamp(fetch_head.stat().st_mtime, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    payload["headBranch"] = branch_text if branch_code == 0 else ""
    payload["headCommit"] = head_text if head_code == 0 else ""
    payload["defaultBranch"] = default_branch
    payload["remoteUrl"] = remote_url_text if remote_url_code == 0 else ""
    dirty_lines = [line for line in status_text.splitlines() if line.strip()] if status_code == 0 else []
    payload["dirty"] = bool(dirty_lines)
    payload["dirtyCount"] = len(dirty_lines)
    if remote_url_code != 0:
        payload["authState"] = "missing_remote"
        payload["remoteReachability"] = "missing_remote"
    else:
        ls_code, ls_text = git_text(repo_path, "ls-remote", "--heads", remote_name)
        if ls_code == 0:
            payload["authState"] = "valid"
            payload["remoteReachability"] = "reachable"
        else:
            lowered = ls_text.lower()
            if "authentication" in lowered or "permission" in lowered or "denied" in lowered:
                payload["authState"] = "invalid"
            else:
                payload["authState"] = "unknown"
            payload["remoteReachability"] = "unreachable"
    payload["summary"] = (
        f"Owned ME-ANNA repo is on {payload['headBranch'] or payload['defaultBranch'] or 'unknown branch'} and is "
        f"{'dirty' if payload['dirty'] else 'clean'}; remote is {payload['remoteReachability']}."
    )
    return ctl.normalize_owned_repo_state(payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh ME-ANNA owned repo state.")
    parser.add_argument("--workspace", default=str(Path(__file__).resolve().parents[2]))
    args = parser.parse_args()
    workspace = Path(args.workspace).resolve()
    state = repo_state(workspace)
    ctl.write_json_file(workspace / ctl.OWNED_REPO_STATE_REL, state)
    print(
        json.dumps(
            {
                "status": "PASS",
                "reason": ctl.coerce_text(state.get("summary")),
                "ownedRepoState": state,
                "evidencePaths": [str(workspace / ctl.OWNED_REPO_STATE_REL)],
            },
            ensure_ascii=True,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
