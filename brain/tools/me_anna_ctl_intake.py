#!/usr/bin/env python3
"""Grouped intake/proposal/critique/commit wrappers for daemon use."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core
from me_anna_ctl_command_bridge import invoke_command


def turn_start(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_turn_start, workspace, payload)
