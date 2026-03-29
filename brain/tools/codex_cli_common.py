#!/usr/bin/env python3
"""Shared Codex CLI launch helpers.

Hot-turn helpers must avoid visible cmd.exe wrapper windows. Prefer codex.exe,
fall back to direct node+codex.js when needed, and use .cmd only as a last
resort with hidden/no-window subprocess flags.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import time
from typing import Any


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def resolve_codex_command() -> list[str]:
    appdata = coerce_text(os.environ.get("APPDATA"))
    node_exec = shutil.which("node.exe") or shutil.which("node")
    if node_exec:
        js_candidates: list[pathlib.Path] = []
        if appdata:
            js_candidates.append(pathlib.Path(appdata) / "npm" / "node_modules" / "@openai" / "codex" / "bin" / "codex.js")
        js_candidates.append(pathlib.Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "@openai" / "codex" / "bin" / "codex.js")
        cmd_candidates = [shutil.which("codex.cmd"), shutil.which("codex.CMD")]
        for candidate in cmd_candidates:
            path = coerce_text(candidate)
            if not path:
                continue
            cmd_path = pathlib.Path(path)
            js_candidates.insert(0, cmd_path.parent / "node_modules" / "@openai" / "codex" / "bin" / "codex.js")
            js_candidates.insert(0, cmd_path.parent.parent / "node_modules" / "@openai" / "codex" / "bin" / "codex.js")
        seen: set[str] = set()
        for js_path in js_candidates:
            key = str(js_path)
            if key in seen:
                continue
            seen.add(key)
            if js_path.exists():
                return [node_exec, str(js_path)]

    exe_candidates = [
        shutil.which("codex.exe"),
        shutil.which("codex"),
    ]
    for candidate in exe_candidates:
        path = coerce_text(candidate)
        if not path:
            continue
        suffix = pathlib.Path(path).suffix.lower()
        if suffix in {".exe", ""}:
            return [path]

    for candidate in [shutil.which("codex.cmd"), shutil.which("codex.CMD"), shutil.which("codex.ps1")]:
        path = coerce_text(candidate)
        if not path:
            continue
        suffix = pathlib.Path(path).suffix.lower()
        if suffix == ".cmd":
            return [os.environ.get("COMSPEC") or "cmd.exe", "/d", "/c", path]
        if suffix == ".ps1":
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path]
        return [path]
    return ["codex.exe"]


def windows_no_window_kwargs() -> dict[str, Any]:
    if os.name != "nt":
        return {}
    out: dict[str, Any] = {}
    create_no_window = int(getattr(subprocess, "CREATE_NO_WINDOW", 0) or 0)
    if create_no_window:
        out["creationflags"] = create_no_window
    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    startf_use_showwindow = int(getattr(subprocess, "STARTF_USESHOWWINDOW", 0) or 0)
    if startupinfo_cls and startf_use_showwindow:
        startupinfo = startupinfo_cls()
        startupinfo.dwFlags |= startf_use_showwindow
        startupinfo.wShowWindow = 0
        out["startupinfo"] = startupinfo
    return out


def run_codex_exec(
    args: list[str],
    *,
    cwd: pathlib.Path | str | None = None,
    timeout: int | float | None = None,
) -> tuple[subprocess.CompletedProcess[str], int]:
    command = [*resolve_codex_command(), *args]
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd) if cwd is not None else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1, int(timeout)) if timeout is not None else None,
            check=False,
            **windows_no_window_kwargs(),
        )
    except subprocess.TimeoutExpired as exc:
        proc = subprocess.CompletedProcess(
            command,
            -1,
            str(exc.stdout or ""),
            f"timeout: {exc}",
        )
    latency_ms = int((time.perf_counter() - started) * 1000)
    return proc, latency_ms
