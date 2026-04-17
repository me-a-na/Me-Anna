#!/usr/bin/env python3
"""Thin bridge for invoking me_anna_ctl_core commands with injected JSON payloads."""

from __future__ import annotations

import argparse
import pathlib
import threading
from typing import Any, Callable

import me_anna_ctl_core as core


CommandFn = Callable[[argparse.Namespace], dict[str, Any]]
_THREAD_LOCAL = threading.local()
_MISSING = object()
_PARSE_JSON_STDIN_WRAPPED = False
_ORIGINAL_PARSE_JSON_STDIN = None


def workspace_args(workspace: pathlib.Path, **overrides: Any) -> argparse.Namespace:
    payload = {"workspace": str(pathlib.Path(workspace).resolve())}
    payload.update(overrides)
    return argparse.Namespace(**payload)


def _ensure_thread_safe_parse_json_stdin() -> None:
    global _PARSE_JSON_STDIN_WRAPPED, _ORIGINAL_PARSE_JSON_STDIN
    if _PARSE_JSON_STDIN_WRAPPED:
        return
    _ORIGINAL_PARSE_JSON_STDIN = core.parse_json_stdin

    def _thread_safe_parse_json_stdin() -> dict[str, Any]:
        payload = getattr(_THREAD_LOCAL, "payload", _MISSING)
        if isinstance(payload, dict):
            return payload
        return _ORIGINAL_PARSE_JSON_STDIN()

    core.parse_json_stdin = _thread_safe_parse_json_stdin
    _PARSE_JSON_STDIN_WRAPPED = True


def invoke_command(
    func: CommandFn,
    workspace: pathlib.Path,
    payload: dict[str, Any] | None = None,
    *,
    args_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    _ensure_thread_safe_parse_json_stdin()
    previous_payload = getattr(_THREAD_LOCAL, "payload", _MISSING)
    _THREAD_LOCAL.payload = payload if isinstance(payload, dict) else {}
    try:
        return func(workspace_args(workspace, **(args_overrides if isinstance(args_overrides, dict) else {})))
    finally:
        if previous_payload is _MISSING:
            try:
                delattr(_THREAD_LOCAL, "payload")
            except AttributeError:
                pass
        else:
            _THREAD_LOCAL.payload = previous_payload
