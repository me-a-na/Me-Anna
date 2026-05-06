#!/usr/bin/env python3
"""Focused proof for WB-005 LFS push guard."""

from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_workbench_lfs_push_guard as guard


def run(cmd: list[str], cwd: pathlib.Path) -> None:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"{cmd} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    root = pathlib.Path(tempfile.mkdtemp(prefix="wb005-lfs-"))
    try:
        run(["git", "init", "-b", "main"], root)
        run(["git", "config", "user.email", "wb005@example.invalid"], root)
        run(["git", "config", "user.name", "WB005 Test"], root)
        (root / ".gitattributes").write_text("*.bin filter=lfs diff=lfs merge=lfs -text\n", encoding="utf-8")
        (root / "README.md").write_text("base\n", encoding="utf-8")
        run(["git", "add", ".gitattributes", "README.md"], root)
        run(["git", "commit", "-m", "base"], root)
        run(["git", "checkout", "-b", "codex/wb005-doc"], root)
        (root / "docs").mkdir()
        (root / "docs" / "proof.md").write_text("proof\n", encoding="utf-8")
        run(["git", "add", "docs/proof.md"], root)
        run(["git", "commit", "-m", "doc proof"], root)
        clean = guard.check_push_guard(repo=root, base_ref="main", head_ref="HEAD", remote="none", branch="codex/wb005-doc")
        require(clean.get("status") == "PASS", f"doc-only branch must pass: {clean}", failures)
        require(clean.get("safeToPush") is True, f"doc-only branch safeToPush expected: {clean}", failures)

        run(["git", "checkout", "main"], root)
        run(["git", "checkout", "-b", "codex/wb005-lfs"], root)
        (root / "model.bin").write_bytes(b"large-model-placeholder")
        run(["git", "add", "model.bin"], root)
        run(["git", "commit", "-m", "lfs candidate"], root)
        blocked = guard.check_push_guard(repo=root, base_ref="main", head_ref="HEAD", remote="none", branch="codex/wb005-lfs")
        require(blocked.get("status") == "FAIL", f"LFS path branch must fail: {blocked}", failures)
        require("model.bin" in blocked.get("lfsTouchedFiles", []), f"LFS path must be reported: {blocked}", failures)
        require("lfs_tracked_paths_changed" in blocked.get("failures", []), f"LFS failure code expected: {blocked}", failures)
        if failures:
            print("FAIL workbench_lfs_push_guard_selftest")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS workbench_lfs_push_guard_selftest")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
