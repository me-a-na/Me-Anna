#!/usr/bin/env python3
"""WB-005 push guard for ME-ANNA workbench branches.

The guard is protocol/path safety only. It rejects pushes that would include
LFS-tracked path changes or dirty LFS state unless explicitly overridden by a
future approved workflow. It does not decide semantic ownership or speaker law.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import argparse
import json
import subprocess


GUARD_SCHEMA_VERSION = "wb005.workbench_lfs_push_guard.v1"
AUTHORITY_BOUNDARY = (
    "LFS push guard can inspect git diff, attributes, and LFS status before a "
    "workbench branch push. It cannot speak, commit truth, run models, mutate "
    "live controller behavior, or bypass review."
)


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def run_git(repo: Path, args: list[str], *, timeout: int = 60) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        return {
            "command": ["git", "-C", str(repo), *args],
            "returnCode": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
            "ok": proc.returncode == 0,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": ["git", "-C", str(repo), *args],
            "returnCode": -1,
            "stdout": exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
            "stderr": exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or ""),
            "ok": False,
            "timedOut": True,
        }


def changed_files(repo: Path, base_ref: str, head_ref: str) -> list[str]:
    result = run_git(repo, ["diff", "--name-only", f"{base_ref}...{head_ref}"])
    if not result.get("ok"):
        result = run_git(repo, ["diff", "--name-only", f"{base_ref}", head_ref])
    return [line.strip().replace("\\", "/") for line in coerce_text(result.get("stdout")).splitlines() if line.strip()]


def lfs_tracked_changed_files(repo: Path, files: list[str]) -> list[str]:
    if not files:
        return []
    result = run_git(repo, ["check-attr", "filter", "--", *files], timeout=120)
    out: list[str] = []
    for line in coerce_text(result.get("stdout")).splitlines():
        # Example: docs/file.bin: filter: lfs
        parts = line.split(":", 2)
        if len(parts) == 3 and parts[2].strip() == "lfs":
            out.append(parts[0].replace("\\", "/"))
    return sorted(set(out))


def lfs_status(repo: Path) -> dict[str, Any]:
    result = run_git(repo, ["lfs", "status", "--porcelain"], timeout=120)
    stdout = coerce_text(result.get("stdout"))
    stderr = coerce_text(result.get("stderr"))
    if not result.get("ok") and ("not a git command" in stderr.lower() or "git: 'lfs'" in stderr.lower()):
        return {"available": False, "clean": True, "stdout": "", "stderr": stderr, "statusLines": []}
    lines = [line for line in stdout.splitlines() if line.strip()]
    return {"available": result.get("ok"), "clean": len(lines) == 0, "stdout": stdout, "stderr": stderr, "statusLines": lines}


def lfs_push_dry_run(repo: Path, remote: str, head_ref: str) -> dict[str, Any]:
    if not remote or remote == "none":
        return {"available": True, "skipped": True, "clean": True, "statusLines": [], "stdout": "", "stderr": ""}
    result = run_git(repo, ["lfs", "push", "--dry-run", remote, head_ref], timeout=180)
    stdout = coerce_text(result.get("stdout"))
    stderr = coerce_text(result.get("stderr"))
    if not result.get("ok") and ("not a git command" in stderr.lower() or "git: 'lfs'" in stderr.lower()):
        return {"available": False, "skipped": True, "clean": True, "statusLines": [], "stdout": "", "stderr": stderr}
    lines = [line for line in (stdout + "\n" + stderr).splitlines() if line.strip()]
    return {
        "available": result.get("ok"),
        "skipped": False,
        "clean": len(lines) == 0,
        "statusLines": lines,
        "stdout": stdout,
        "stderr": stderr,
    }


def check_push_guard(
    *,
    repo: Path,
    base_ref: str,
    head_ref: str = "HEAD",
    remote: str = "canonical",
    branch: str = "",
    allow_lfs: bool = False,
) -> dict[str, Any]:
    files = changed_files(repo, base_ref, head_ref)
    lfs_files = lfs_tracked_changed_files(repo, files)
    lfs = lfs_status(repo)
    lfs_dry_run = lfs_push_dry_run(repo, remote, head_ref)
    failures: list[str] = []
    if lfs_files and not allow_lfs:
        failures.append("lfs_tracked_paths_changed")
    if not lfs.get("clean") and not allow_lfs:
        failures.append("lfs_status_not_clean")
    if not lfs_dry_run.get("clean") and not allow_lfs:
        failures.append("lfs_push_would_upload_objects")
    diff_check = run_git(repo, ["diff", "--check", f"{base_ref}...{head_ref}"])
    if not diff_check.get("ok"):
        failures.append("git_diff_check_failed")
    status = "PASS" if not failures else "FAIL"
    return {
        "kind": "WorkbenchLfsPushGuardResult",
        "schemaVersion": GUARD_SCHEMA_VERSION,
        "repo": str(repo),
        "baseRef": base_ref,
        "headRef": head_ref,
        "remote": remote,
        "branch": branch,
        "changedFiles": files,
        "lfsTouchedFiles": lfs_files,
        "lfsStatus": lfs,
        "lfsPushDryRun": lfs_dry_run,
        "diffCheck": diff_check,
        "failures": failures,
        "safeToPush": status == "PASS",
        "status": status,
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WB-005 workbench LFS push guard")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--repo", required=True)
    check.add_argument("--base-ref", required=True)
    check.add_argument("--head-ref", default="HEAD")
    check.add_argument("--remote", default="canonical")
    check.add_argument("--branch", default="")
    check.add_argument("--allow-lfs", action="store_true")
    args = parser.parse_args(argv)
    result = check_push_guard(
        repo=Path(args.repo),
        base_ref=args.base_ref,
        head_ref=args.head_ref,
        remote=args.remote,
        branch=args.branch,
        allow_lfs=args.allow_lfs,
    )
    print(json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True))
    return 0 if result.get("status") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
