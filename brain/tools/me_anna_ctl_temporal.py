#!/usr/bin/env python3
"""Grouped temporal/outbound/delivery controller wrappers for daemon use."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core
from me_anna_ctl_command_bridge import invoke_command


def temporal_reconcile(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_temporal_law_reconcile, workspace, payload)


def outbound_reconcile(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_outbound_action_reconcile, workspace, payload)


def delivery_run(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_deliver_operator_messages, workspace, payload)
