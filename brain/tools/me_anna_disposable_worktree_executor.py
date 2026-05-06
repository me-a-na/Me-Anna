#!/usr/bin/env python3
"""WB-005 disposable worktree executor for ME-ANNA workbench tasks.

This runner creates a bounded git worktree from ME-ANNA's owned repo, applies a
single explicit write inside declared scope, runs tests, captures diff/proof,
optionally commits/pushes/opens a PR, records a WorkbenchTrajectoryRecord, and
returns the owned repo to the base branch. It is a tool/workbench boundary, not
a speaker or controller-truth committer.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import argparse
import base64
import json
import os
import shutil
import subprocess

import me_anna_openclaw_workbench_task_env as task_env
import me_anna_workbench_lfs_push_guard as lfs_guard
import me_anna_workbench_trajectory as trajectory_mod


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
EXECUTOR_SCHEMA_VERSION = "wb005.disposable_worktree_executor.v1"
DEFAULT_OWNED_REPO = Path(r"C:\Users\Ceausexu\ME-ANNA\owned-repo")
DEFAULT_WORKTREE_ROOT = Path(r"C:\Users\Ceausexu\ME-ANNA\worktrees")
DEFAULT_BASE = "codex/hermes-adaptation"
DEFAULT_DOCKER_IMAGE = "searxng/searxng:latest"

AUTHORITY_BOUNDARY = (
    "Disposable worktree executor may create bounded worktrees, edit only "
    "declared write-scope files inside those worktrees, run tests, capture "
    "diff/proof, and optionally push/open a PR after guard checks. It cannot "
    "speak for ME-ANNA, commit controller truth, merge, mutate live FastLane "
    "runtime, deliver operator-facing content, train DreamerV3/CfC, or "
    "activate P25."
)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    return []


def run_cmd(
    cmd: list[str] | str,
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: int = 180,
    shell: bool = False,
) -> dict[str, Any]:
    started = now_iso()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
            shell=shell,
        )
        return {
            "command": cmd,
            "cwd": str(cwd),
            "startedAt": started,
            "completedAt": now_iso(),
            "returnCode": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
            "ok": proc.returncode == 0,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": cmd,
            "cwd": str(cwd),
            "startedAt": started,
            "completedAt": now_iso(),
            "returnCode": -1,
            "stdout": exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
            "stderr": exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or ""),
            "ok": False,
            "timedOut": True,
        }


def normalized_rel(path: str) -> str:
    clean = coerce_text(path).replace("\\", "/").lstrip("/")
    if not clean or clean.startswith("../") or "/../" in clean or clean == "..":
        raise ValueError(f"unsafe relative path: {path}")
    return clean


def path_allowed(path: str, scopes: list[str]) -> bool:
    rel = normalized_rel(path)
    for raw_scope in scopes:
        scope = normalized_rel(raw_scope)
        if scope.endswith("/**"):
            if rel == scope[:-3] or rel.startswith(scope[:-2]):
                return True
        elif scope.endswith("/"):
            if rel.startswith(scope):
                return True
        elif rel == scope:
            return True
    return False


def ensure_within(parent: Path, child: Path) -> None:
    parent_resolved = parent.resolve()
    child_resolved = child.resolve()
    if child_resolved != parent_resolved and parent_resolved not in child_resolved.parents:
        raise ValueError(f"unsafe path outside expected root: {child_resolved} not under {parent_resolved}")


def docker_write_file(worktree: Path, rel_path: str, content: str, image: str = DEFAULT_DOCKER_IMAGE) -> dict[str, Any]:
    encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
    script = (
        'set -eu; target="/work/${WB_WRITE_PATH}"; mkdir -p "$(dirname "$target")"; '
        'printf "%s" "$WB_WRITE_CONTENT_B64" | base64 -d > "$target"; test -f "$target"'
    )
    return run_cmd(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{str(worktree)}:/work",
            "-e",
            f"WB_WRITE_PATH={rel_path}",
            "-e",
            f"WB_WRITE_CONTENT_B64={encoded}",
            "--entrypoint",
            "sh",
            image,
            "-lc",
            script,
        ],
        cwd=worktree,
        timeout=180,
    )


def host_write_file(worktree: Path, rel_path: str, content: str) -> dict[str, Any]:
    target = worktree / normalized_rel(rel_path)
    ensure_within(worktree, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {
        "command": ["host_write_file", rel_path],
        "cwd": str(worktree),
        "startedAt": now_iso(),
        "completedAt": now_iso(),
        "returnCode": 0,
        "stdout": "",
        "stderr": "",
        "ok": True,
    }


def summarize_command(result: dict[str, Any], limit: int = 900) -> dict[str, Any]:
    stdout = " ".join(coerce_text(result.get("stdout")).split())
    stderr = " ".join(coerce_text(result.get("stderr")).split())
    return {
        "command": result.get("command"),
        "returnCode": result.get("returnCode"),
        "ok": result.get("ok"),
        "stdoutSummary": stdout[:limit],
        "stderrSummary": stderr[:limit],
    }


def executor_run(
    *,
    workspace: Path,
    owned_repo: Path,
    worktree_root: Path,
    task_id: str,
    objective: str,
    base: str,
    branch: str,
    write_file: str,
    write_content: str,
    write_scope: list[str],
    read_scope: list[str],
    test_commands: list[str],
    commit_message: str,
    use_docker_write: bool = False,
    docker_image: str = DEFAULT_DOCKER_IMAGE,
    push_remote: str = "",
    create_pr: bool = False,
    pr_repo: str = "",
    pr_base: str = "",
    pr_title: str = "",
    pr_body: str = "",
    gh_config_dir: Path | None = None,
    cleanup_worktree: bool = True,
    delete_local_branch_after_cleanup: bool = False,
) -> dict[str, Any]:
    started = now_iso()
    if not owned_repo.exists():
        raise FileNotFoundError(f"owned repo missing: {owned_repo}")
    worktree_root.mkdir(parents=True, exist_ok=True)
    worktree = worktree_root / normalized_rel(task_id)
    ensure_within(worktree_root, worktree)
    if worktree.exists():
        raise FileExistsError(f"worktree already exists: {worktree}")
    rel_write = normalized_rel(write_file)
    if not path_allowed(rel_write, write_scope):
        raise ValueError(f"write file {rel_write} is outside write scope {write_scope}")
    commands: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    status = "FAIL"
    commit_hash = ""
    pr_url = ""
    push_result: dict[str, Any] = {"status": "not_requested"}
    guard_result: dict[str, Any] = {}
    error_message = ""
    try:
        commands.append(run_cmd(["git", "-C", str(owned_repo), "checkout", base], cwd=workspace, timeout=120))
        if not commands[-1].get("ok"):
            raise RuntimeError(f"failed to checkout base {base}: {commands[-1]}")
        commands.append(run_cmd(["git", "-C", str(owned_repo), "worktree", "add", "-B", branch, str(worktree), base], cwd=workspace, timeout=240))
        if not commands[-1].get("ok"):
            raise RuntimeError(f"failed to create worktree: {commands[-1]}")
        observations.append({"ref": "worktree", "summary": f"Created disposable worktree {worktree} from {base} on {branch}."})

        if use_docker_write:
            write_result = docker_write_file(worktree, rel_write, write_content, docker_image)
        else:
            write_result = host_write_file(worktree, rel_write, write_content)
        commands.append(write_result)
        if not write_result.get("ok"):
            raise RuntimeError(f"bounded write failed: {write_result}")
        observations.append({"ref": rel_write, "summary": "Bounded worktree write completed inside declared scope."})

        commands.append(run_cmd(["git", "diff", "--check"], cwd=worktree, timeout=120))
        if not commands[-1].get("ok"):
            raise RuntimeError(f"git diff --check failed before commit: {commands[-1]}")
        test_results = []
        for test_command in test_commands:
            result = run_cmd(test_command, cwd=worktree, timeout=240, shell=True)
            commands.append(result)
            test_results.append(result)
            if not result.get("ok"):
                raise RuntimeError(f"test command failed: {result}")

        commands.append(run_cmd(["git", "status", "--short"], cwd=worktree, timeout=60))
        commands.append(run_cmd(["git", "diff", "--stat"], cwd=worktree, timeout=60))
        commands.append(run_cmd(["git", "add", rel_write], cwd=worktree, timeout=60))
        if not commands[-1].get("ok"):
            raise RuntimeError(f"git add failed: {commands[-1]}")
        commands.append(run_cmd(["git", "commit", "-m", commit_message], cwd=worktree, timeout=180))
        if not commands[-1].get("ok"):
            raise RuntimeError(f"git commit failed: {commands[-1]}")
        commit_hash_result = run_cmd(["git", "rev-parse", "HEAD"], cwd=worktree, timeout=60)
        commands.append(commit_hash_result)
        commit_hash = coerce_text(commit_hash_result.get("stdout"))

        guard_result = lfs_guard.check_push_guard(repo=worktree, base_ref=base, head_ref="HEAD", remote=push_remote or "none", branch=branch)
        if guard_result.get("status") != "PASS":
            raise RuntimeError(f"LFS push guard failed: {guard_result}")

        if push_remote:
            push = run_cmd(["git", "push", push_remote, f"HEAD:refs/heads/{branch}"], cwd=worktree, timeout=600)
            commands.append(push)
            push_result = push
            if not push.get("ok"):
                raise RuntimeError(f"git push failed: {push}")
            observations.append({"ref": f"{push_remote}/{branch}", "summary": "Branch push completed after LFS guard PASS."})

        if create_pr:
            if not pr_repo or not pr_base:
                raise ValueError("create_pr requires pr_repo and pr_base")
            gh_env = os.environ.copy()
            if gh_config_dir:
                gh_env["GH_CONFIG_DIR"] = str(gh_config_dir)
            pr_cmd = [
                "gh",
                "pr",
                "create",
                "--repo",
                pr_repo,
                "--base",
                pr_base,
                "--head",
                branch,
                "--title",
                pr_title or commit_message,
                "--body",
                pr_body or "WB-006 workbench pilot. No merge requested.",
            ]
            pr = run_cmd(pr_cmd, cwd=worktree, env=gh_env, timeout=240)
            commands.append(pr)
            if not pr.get("ok"):
                # If the PR already exists, collect it instead of treating a
                # repeated proof run as a mutation failure.
                view = run_cmd(["gh", "pr", "view", branch, "--repo", pr_repo, "--json", "url,state,number"], cwd=worktree, env=gh_env, timeout=120)
                commands.append(view)
                if not view.get("ok"):
                    raise RuntimeError(f"gh pr create/view failed: create={pr} view={view}")
                pr_url = coerce_text(view.get("stdout"))
            else:
                pr_url = coerce_text(pr.get("stdout"))
            observations.append({"ref": pr_url, "summary": "Canonical PR evidence recorded; no merge performed."})
        status = "PASS"
    except Exception as exc:
        error_message = f"{type(exc).__name__}: {exc}"
        observations.append({"ref": "executor_error", "summary": error_message})
    finally:
        switch_back = run_cmd(["git", "-C", str(owned_repo), "checkout", base], cwd=workspace, timeout=120)
        commands.append(switch_back)
        if cleanup_worktree and worktree.exists():
            ensure_within(worktree_root, worktree)
            remove = run_cmd(["git", "-C", str(owned_repo), "worktree", "remove", "--force", str(worktree)], cwd=workspace, timeout=240)
            commands.append(remove)
        if delete_local_branch_after_cleanup:
            delete_branch = run_cmd(["git", "-C", str(owned_repo), "branch", "-D", branch], cwd=workspace, timeout=120)
            commands.append(delete_branch)

    completed = now_iso()
    task = task_env.build_task_envelope(
        objective=objective,
        operator_ref="operator:wb005",
        request_ref=f"request:{task_id}",
        target_boundary_id="openclaw_disposable_worktree_executor",
        read_scope=read_scope,
        write_scope=write_scope,
        rollback_boundary=f"Delete branch {branch}; remove worktree {worktree}; owned repo checkout {base}.",
        required_tests=["git diff --check", *test_commands, "workbench_lfs_push_guard"],
        verifier_target="disposable_worktree_executor_selftest",
        created_at=started,
    )
    task_env.persist_task_envelope(workspace, task)
    verifier = {
        "status": "PASS" if status == "PASS" else "FAIL",
        "passed": status == "PASS",
        "verifier": "me_anna_disposable_worktree_executor",
        "lfsGuardStatus": guard_result.get("status"),
        "commitHash": commit_hash,
        "prUrl": pr_url,
        "errorMessage": error_message,
    }
    trajectory = trajectory_mod.build_trajectory(
        task_envelope=task,
        tool_actions=[summarize_command(item) for item in commands],
        observations=observations,
        diff_summary=f"Workbench branch {branch}; commit {commit_hash or 'not_committed'}; PR {pr_url or 'not_created'}; LFS guard {guard_result.get('status', 'not_run')}.",
        file_refs=[rel_write],
        tests_run=["git diff --check", *test_commands, "workbench_lfs_push_guard"],
        verifier_result=verifier,
        outcome_class="proof_passed" if status == "PASS" else "proof_failed",
        contamination_status="clean" if status == "PASS" else "failed_proof_not_accepted",
        started_at=started,
        completed_at=completed,
    )
    trajectory_mod.persist_trajectory(workspace, trajectory)
    return {
        "kind": "DisposableWorkbenchRunResult",
        "schemaVersion": EXECUTOR_SCHEMA_VERSION,
        "status": status,
        "workspace": str(workspace),
        "ownedRepo": str(owned_repo),
        "worktree": str(worktree),
        "base": base,
        "branch": branch,
        "writeFile": rel_write,
        "commitHash": commit_hash,
        "pushResult": summarize_command(push_result) if isinstance(push_result, dict) else push_result,
        "prUrl": pr_url,
        "lfsGuard": guard_result,
        "errorMessage": error_message,
        "rollbackCommand": f"git -C {owned_repo} push {push_remote or '<remote>'} :refs/heads/{branch}",
        "cleanupWorktree": cleanup_worktree,
        "deleteLocalBranchAfterCleanup": delete_local_branch_after_cleanup,
        "trajectoryId": trajectory.get("trajectoryId"),
        "workbenchTaskId": task.get("workbenchTaskId"),
        "authorityBoundary": AUTHORITY_BOUNDARY,
    }


def read_content_arg(args: argparse.Namespace) -> str:
    if args.write_content_file:
        return Path(args.write_content_file).read_text(encoding="utf-8")
    return args.write_content or ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WB-005 disposable worktree executor")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    run.add_argument("--owned-repo", default=str(DEFAULT_OWNED_REPO))
    run.add_argument("--worktree-root", default=str(DEFAULT_WORKTREE_ROOT))
    run.add_argument("--task-id", required=True)
    run.add_argument("--objective", required=True)
    run.add_argument("--base", default=DEFAULT_BASE)
    run.add_argument("--branch", required=True)
    run.add_argument("--write-file", required=True)
    run.add_argument("--write-content", default="")
    run.add_argument("--write-content-file", default="")
    run.add_argument("--write-scope", action="append", default=[])
    run.add_argument("--read-scope", action="append", default=[])
    run.add_argument("--test-command", action="append", default=[])
    run.add_argument("--commit-message", required=True)
    run.add_argument("--use-docker-write", action="store_true")
    run.add_argument("--docker-image", default=DEFAULT_DOCKER_IMAGE)
    run.add_argument("--push-remote", default="")
    run.add_argument("--create-pr", action="store_true")
    run.add_argument("--pr-repo", default="")
    run.add_argument("--pr-base", default="")
    run.add_argument("--pr-title", default="")
    run.add_argument("--pr-body", default="")
    run.add_argument("--gh-config-dir", default="")
    run.add_argument("--keep-worktree", action="store_true")
    run.add_argument("--delete-local-branch-after-cleanup", action="store_true")
    args = parser.parse_args(argv)
    result = executor_run(
        workspace=Path(args.workspace),
        owned_repo=Path(args.owned_repo),
        worktree_root=Path(args.worktree_root),
        task_id=args.task_id,
        objective=args.objective,
        base=args.base,
        branch=args.branch,
        write_file=args.write_file,
        write_content=read_content_arg(args),
        write_scope=args.write_scope or [args.write_file],
        read_scope=args.read_scope or ["brain/tools/**", "docs/**", "PLANS.md"],
        test_commands=args.test_command,
        commit_message=args.commit_message,
        use_docker_write=args.use_docker_write,
        docker_image=args.docker_image,
        push_remote=args.push_remote,
        create_pr=args.create_pr,
        pr_repo=args.pr_repo,
        pr_base=args.pr_base,
        pr_title=args.pr_title,
        pr_body=args.pr_body,
        gh_config_dir=Path(args.gh_config_dir) if args.gh_config_dir else None,
        cleanup_worktree=not args.keep_worktree,
        delete_local_branch_after_cleanup=args.delete_local_branch_after_cleanup,
    )
    print(json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True))
    return 0 if result.get("status") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
