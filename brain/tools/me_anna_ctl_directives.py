#!/usr/bin/env python3
"""Grouped directives/approval wrappers for daemon-aligned imports."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core
from me_anna_ctl_command_bridge import invoke_command


def operator_directive_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return core.cmd_operator_directive_review(core.argparse.Namespace(workspace=str(pathlib.Path(workspace).resolve())))


def operator_directive_set(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_operator_directive_set, workspace, payload)
