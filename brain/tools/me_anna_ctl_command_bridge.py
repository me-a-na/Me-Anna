#!/usr/bin/env python3
"""Thin bridge for invoking me_anna_ctl_core commands with injected JSON payloads."""

from __future__ import annotations

import argparse
import pathlib
from typing import Any, Callable

import me_anna_ctl_core as core


CommandFn = Callable[[argparse.Namespace], dict[str, Any]]


def workspace_args(workspace: pathlib.Path) -> argparse.Namespace:
    return argparse.Namespace(workspace=str(pathlib.Path(workspace).resolve()))


def invoke_command(func: CommandFn, workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    original = core.parse_json_stdin
    core.parse_json_stdin = lambda: payload if isinstance(payload, dict) else {}
    try:
        return func(workspace_args(workspace))
    finally:
        core.parse_json_stdin = original
