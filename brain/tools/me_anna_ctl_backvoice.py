#!/usr/bin/env python3
"""Grouped backvoice transport and worker-state wrappers for daemon use."""

from __future__ import annotations

import pathlib
from typing import Any

import me_anna_ctl_core as core


def backvoice_worker_review(workspace: pathlib.Path, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return core.cmd_backvoice_worker_review(core.argparse.Namespace(workspace=str(pathlib.Path(workspace).resolve())))
