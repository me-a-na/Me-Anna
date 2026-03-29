#!/usr/bin/env python3
"""Grouped healing/lane-health/failover/wake wrappers for daemon use."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core
from me_anna_ctl_command_bridge import invoke_command


def wake_consume(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_consume_wake_queue, workspace, payload)


def healing_run(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_healing_cycle, workspace, payload)
