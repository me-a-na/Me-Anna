#!/usr/bin/env python3
"""Shared low-level controller I/O helpers.

This module owns generic hidden/no-window subprocess execution so hot runtime
paths do not open visible Windows shells.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
from typing import Any


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def hidden_subprocess_kwargs() -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    if os.name != "nt":
        return kwargs
    creationflags = int(getattr(subprocess, "CREATE_NO_WINDOW", 0) or 0)
    if creationflags:
        kwargs["creationflags"] = creationflags
    startupinfo_cls = getattr(subprocess, "STARTUPINFO", None)
    startf_use_showwindow = int(getattr(subprocess, "STARTF_USESHOWWINDOW", 0) or 0)
    if startupinfo_cls and startf_use_showwindow:
        startupinfo = startupinfo_cls()
        startupinfo.dwFlags |= startf_use_showwindow
        startupinfo.wShowWindow = 0
        kwargs["startupinfo"] = startupinfo
    return kwargs


def run_hidden_subprocess(
    command: list[str],
    *,
    cwd: pathlib.Path | str | None = None,
    timeout: int | float | None = None,
    input_text: str | None = None,
    env: dict[str, str] | None = None,
    check: bool = False,
    capture_output: bool = True,
) -> subprocess.CompletedProcess[str]:
    kwargs: dict[str, Any] = {
        "cwd": str(cwd) if cwd is not None else None,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "check": check,
        **hidden_subprocess_kwargs(),
    }
    if timeout is not None:
        kwargs["timeout"] = max(1, int(timeout))
    if input_text is not None:
        kwargs["input"] = input_text
    if env is not None:
        kwargs["env"] = env
    if capture_output:
        kwargs["capture_output"] = True
    return subprocess.run(command, **kwargs)


def popen_hidden(
    command: list[str],
    *,
    cwd: pathlib.Path | str | None = None,
    stdin: Any = subprocess.DEVNULL,
    stdout: Any = subprocess.DEVNULL,
    stderr: Any = subprocess.DEVNULL,
    env: dict[str, str] | None = None,
    extra_kwargs: dict[str, Any] | None = None,
) -> subprocess.Popen[Any]:
    kwargs: dict[str, Any] = {
        "cwd": str(cwd) if cwd is not None else None,
        "stdin": stdin,
        "stdout": stdout,
        "stderr": stderr,
        **hidden_subprocess_kwargs(),
    }
    if env is not None:
        kwargs["env"] = env
    if isinstance(extra_kwargs, dict):
        kwargs.update(extra_kwargs)
    return subprocess.Popen(command, **kwargs)


def parse_json_output(raw: str) -> dict[str, Any] | None:
    text = coerce_text(raw)
    if not text:
        return None
    candidates = [text] + [line.strip() for line in text.splitlines() if line.strip()]
    for candidate in reversed(candidates):
        if not candidate.startswith("{"):
            continue
        try:
            parsed = json.loads(candidate)
        except Exception:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None
