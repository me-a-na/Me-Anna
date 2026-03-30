#!/usr/bin/env python3
"""Grouped runtime/status/recover controller wrappers for daemon use."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core
from me_anna_ctl_command_bridge import invoke_command


def status_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return core.cmd_status(core.argparse.Namespace(workspace=str(pathlib.Path(workspace).resolve())))


def turn_state_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_turn_state, workspace, payload)


def debug_context_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_debug_context, workspace, payload)


def recover_get(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_recover, workspace, payload)


def temporal_awareness_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_temporal_awareness_review, workspace, payload)


def spacetime_journal_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_spacetime_journal_review, workspace, payload)


def spacetime_journal_import(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_spacetime_journal_import, workspace, payload)


def due_task_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_due_task_review, workspace, payload)


def headvoice_query_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_headvoice_query_review, workspace, payload)


def headvoice_query_import(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_headvoice_query_import, workspace, payload)


def headvoice_query_reconcile(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return invoke_command(core.cmd_headvoice_query_reconcile, workspace, payload)
