#!/usr/bin/env python3
"""Grouped monitoring/reconcile wrappers for daemon use."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core
from me_anna_ctl_command_bridge import invoke_command


def sensor_watch(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_sensor_watch, workspace, payload)


def reconcile_11d(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_11d_reconcile, workspace, payload)


def refresh_implementation_awareness(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_implementation_awareness_refresh, workspace, payload)


def idle_deliberation_drain(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_idle_deliberation_drain, workspace, payload)
