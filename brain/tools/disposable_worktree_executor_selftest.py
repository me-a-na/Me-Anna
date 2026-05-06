#!/usr/bin/env python3
"""Focused proof for WB-005 disposable worktree executor."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_disposable_worktree_executor as executor
import me_anna_workbench_trajectory as trajectory_mod


def run(cmd: list[str], cwd: pathlib.Path) -> None:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"{cmd} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    root = pathlib.Path(tempfile.mkdtemp(prefix="wb005-executor-"))
    try:
        workspace = root / "workspace"
        owned = root / "owned-repo"
        worktrees = root / "worktrees"
        workspace.mkdir()
        owned.mkdir()
        run(["git", "init", "-b", "codex/hermes-adaptation"], owned)
        run(["git", "config", "user.email", "me-a-na@example.invalid"], owned)
        run(["git", "config", "user.name", "ME-ANNA"], owned)
        (owned / "README.md").write_text("owned repo\n", encoding="utf-8")
        run(["git", "add", "README.md"], owned)
        run(["git", "commit", "-m", "base"], owned)

        content = """#!/usr/bin/env python3
from __future__ import annotations


def main() -> int:
    print("PASS owned_repo_identity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""
        result = executor.executor_run(
            workspace=workspace,
            owned_repo=owned,
            worktree_root=worktrees,
            task_id="wb005-selftest",
            objective="Prove disposable worktree executor can make a scoped code edit, run a test, commit, clean up, and record trajectory.",
            base="codex/hermes-adaptation",
            branch="codex/wb005-selftest",
            write_file="brain/tools/owned_repo_identity_selftest.py",
            write_content=content,
            write_scope=["brain/tools/owned_repo_identity_selftest.py"],
            read_scope=["brain/tools/**", "README.md"],
            test_commands=["python brain/tools/owned_repo_identity_selftest.py"],
            commit_message="Add owned repo identity selftest",
            use_docker_write=False,
            cleanup_worktree=True,
            delete_local_branch_after_cleanup=True,
        )
        require(result.get("status") == "PASS", f"executor should pass: {result}", failures)
        require(result.get("commitHash"), f"executor must produce commit hash: {result}", failures)
        require(not (worktrees / "wb005-selftest").exists(), f"worktree must be cleaned up: {result}", failures)
        branch = subprocess.run(["git", "branch", "--show-current"], cwd=str(owned), text=True, capture_output=True, check=False).stdout.strip()
        require(branch == "codex/hermes-adaptation", f"owned repo must switch back to base branch, got {branch}", failures)
        branches = subprocess.run(["git", "branch", "--list", "codex/wb005-selftest"], cwd=str(owned), text=True, capture_output=True, check=False).stdout.strip()
        require(not branches, f"local proof branch should be deleted on cleanup: {branches}", failures)
        state = trajectory_mod.load_state(workspace)
        latest = state.get("latestTrajectory") if isinstance(state.get("latestTrajectory"), dict) else {}
        require(latest.get("cleanForP23P24") is True, f"trajectory should be clean: {json.dumps(state, sort_keys=True)}", failures)
        require(latest.get("activatesDreamerV3") is False and latest.get("activatesP25") is False, f"trajectory must not activate models: {latest}", failures)

        try:
            executor.executor_run(
                workspace=workspace,
                owned_repo=owned,
                worktree_root=worktrees,
                task_id="wb005-deny",
                objective="Denied write scope proof.",
                base="codex/hermes-adaptation",
                branch="codex/wb005-deny",
                write_file="brain/tools/not_allowed.py",
                write_content="print('no')\n",
                write_scope=["docs/allowed.md"],
                read_scope=["brain/tools/**"],
                test_commands=[],
                commit_message="Denied write",
                use_docker_write=False,
            )
            failures.append("out-of-scope write should raise before worktree mutation")
        except ValueError as exc:
            require("outside write scope" in str(exc), f"expected write scope error: {exc}", failures)

        if failures:
            print("FAIL disposable_worktree_executor_selftest")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS disposable_worktree_executor_selftest")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
