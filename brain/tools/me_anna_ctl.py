#!/usr/bin/env python3
"""Thin compatibility shim for the ME-ANNA controller.

Hot CLI commands are forwarded to the local controller daemon before the heavy
controller core is imported. All attribute access for import-time compatibility
is delegated lazily to ``me_anna_ctl_core``.
"""

from __future__ import annotations

import importlib
import json
import pathlib
import sys
import types
from typing import Any

import me_anna_ctl_rpc as rpc
import me_anna_ctl_runtime as runtime

_CORE = None
_PENDING_OVERRIDES: dict[str, Any] = {}


def _sync_overrides(core: Any) -> None:
    for name, value in list(_PENDING_OVERRIDES.items()):
        if hasattr(core, name):
            setattr(core, name, value)


def _load_core():
    global _CORE
    if _CORE is None:
        _CORE = importlib.import_module("me_anna_ctl_core")
        _sync_overrides(_CORE)
    return _CORE


class _ShimModule(types.ModuleType):
    def __setattr__(self, name: str, value: Any) -> None:  # noqa: D401
        super().__setattr__(name, value)
        if name in {"_CORE", "_PENDING_OVERRIDES"}:
            return
        core = globals().get("_CORE")
        if core is not None and hasattr(core, name):
            setattr(core, name, value)
        else:
            _PENDING_OVERRIDES[name] = value


sys.modules[__name__].__class__ = _ShimModule


def __getattr__(name: str) -> Any:
    return getattr(_load_core(), name)


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(dir(_load_core())))


def _read_stdin_payload(command: str) -> dict[str, Any]:
    if not rpc.command_uses_payload(command):
        return {}
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _read_cli_payload(command: str, argv: list[str]) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    idx = 0
    while idx < len(argv):
        token = str(argv[idx] or "")
        if token == "--workspace":
            idx += 2
            continue
        if token == "--turn-id" and command in {"turn-state", "debug-context"}:
            if idx + 1 < len(argv):
                payload["turnId"] = str(argv[idx + 1] or "")
            idx += 2
            continue
        if token == "--include-synthetic" and command in {"status", "recover", "status-deep", "recover-deep"}:
            payload["includeSynthetic"] = True
            idx += 1
            continue
        idx += 1
    return payload


def _read_command_payload(command: str, argv: list[str]) -> dict[str, Any]:
    payload = _read_stdin_payload(command)
    cli_payload = _read_cli_payload(command, argv)
    if not cli_payload:
        return payload
    merged = payload if isinstance(payload, dict) else {}
    merged.update(cli_payload)
    return merged


def _print_result(result: dict[str, Any]) -> int:
    print(json.dumps(result, ensure_ascii=True))
    return 0 if str(result.get("status") or "").upper() in {"PASS", "SKIP", "WARN"} else 1


def main() -> int:
    argv = sys.argv[1:]
    workspace, command = rpc.parse_workspace_and_command(argv)
    if command in {"status", "recover", "status-deep", "recover-deep"}:
        payload = _read_command_payload(command, argv)
        deep_requested = command in {"status-deep", "recover-deep"}
        if command == "status" and bool(payload.get("includeSynthetic")):
            deep_requested = True
        if command == "recover" and (
            bool(payload.get("includeSynthetic")) or bool(str(payload.get("sessionKey") or "").strip())
        ):
            deep_requested = True
        if command == "status" and not deep_requested:
            return _print_result(runtime.status_get(workspace, payload))
        if command == "recover" and not deep_requested:
            return _print_result(runtime.recover_get(workspace, payload))
        deep_command = "status-deep" if command.startswith("status") else "recover-deep"
        method = rpc.HOT_COMMAND_METHODS[deep_command]
        result = rpc.call_method_with_bootstrap(
            workspace,
            method,
            payload,
            timeout_seconds=rpc.hot_command_timeout_seconds(deep_command),
        )
        return _print_result(result)
    if command in rpc.HOT_COMMANDS:
        method = rpc.HOT_COMMAND_METHODS[command]
        payload = _read_command_payload(command, argv)
        result = rpc.call_method_with_bootstrap(
            workspace,
            method,
            payload,
            timeout_seconds=rpc.hot_command_timeout_seconds(command),
        )
        return _print_result(result)
    core = _load_core()
    return int(core.main())


if __name__ == "__main__":
    raise SystemExit(main())
