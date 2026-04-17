#!/usr/bin/env python3
"""Focused selftest for fast-default status/recover with explicit deep rebuild."""

from __future__ import annotations

import argparse
import pathlib
import tempfile

import me_anna_ctl as ctl
import me_anna_ctl_daemon as daemon
import me_anna_ctl_runtime as runtime


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="controller-core-status-collapse-"))

    original_parse_json_stdin = ctl.parse_json_stdin
    original_status_get = runtime.status_get
    original_recover_get = runtime.recover_get
    original_cmd_status_deep = ctl.cmd_status_deep
    original_cmd_recover_deep = ctl.cmd_recover_deep

    try:
        ctl.parse_json_stdin = lambda: {}
        runtime.status_get = lambda _workspace, _payload=None: {"status": "PASS", "path": "fast_status"}
        runtime.recover_get = lambda _workspace, _payload=None: {"status": "PASS", "path": "fast_recover"}
        ctl.cmd_status_deep = lambda args: {"status": "PASS", "path": "deep_status", "includeSynthetic": bool(getattr(args, "include_synthetic", False))}
        ctl.cmd_recover_deep = lambda args: {
            "status": "PASS",
            "path": "deep_recover",
            "includeSynthetic": bool(getattr(args, "include_synthetic", False)),
            "sessionKey": ctl.coerce_text(ctl._recover_command_payload(args).get("sessionKey")),
        }

        fast_status = ctl.cmd_status(argparse.Namespace(workspace=str(workspace), include_synthetic=False))
        expect(str(fast_status.get("path")) == "fast_status", "default cmd_status should use the fast hot-read path", failures)

        deep_status = ctl.cmd_status(argparse.Namespace(workspace=str(workspace), include_synthetic=True))
        expect(str(deep_status.get("path")) == "deep_status", "status --include-synthetic should promote to deep status", failures)

        ctl.parse_json_stdin = lambda: {}
        fast_recover = ctl.cmd_recover(argparse.Namespace(workspace=str(workspace), include_synthetic=False))
        expect(str(fast_recover.get("path")) == "fast_recover", "default cmd_recover without session scope should use the fast hot-read path", failures)

        ctl.parse_json_stdin = lambda: {"sessionKey": "agent:main:telegram:direct:test"}
        deep_recover = ctl.cmd_recover(argparse.Namespace(workspace=str(workspace), include_synthetic=False))
        expect(str(deep_recover.get("path")) == "deep_recover", "session-scoped recover should promote to deep recover", failures)
        expect(str(deep_recover.get("sessionKey")) == "agent:main:telegram:direct:test", "deep recover should preserve the session key payload", failures)

        ctl.parse_json_stdin = lambda: {}
        deep_recover_synthetic = ctl.cmd_recover(argparse.Namespace(workspace=str(workspace), include_synthetic=True))
        expect(str(deep_recover_synthetic.get("path")) == "deep_recover", "recover --include-synthetic should promote to deep recover", failures)

        parser = ctl.build_parser()
        subparsers_action = next(action for action in parser._actions if getattr(action, "choices", None))
        choices = set(subparsers_action.choices)
        expect({"status-deep", "recover-deep"}.issubset(choices), "parser should expose explicit deep status/recover commands", failures)

        expect(
            daemon.resolve_rpc_lock_class("status.deep") == "maintenance",
            "status.deep should run on the maintenance daemon lock",
            failures,
        )
        expect(
            daemon.resolve_rpc_lock_class("recover.deep") == "maintenance",
            "recover.deep should run on the maintenance daemon lock",
            failures,
        )
    finally:
        ctl.parse_json_stdin = original_parse_json_stdin
        runtime.status_get = original_status_get
        runtime.recover_get = original_recover_get
        ctl.cmd_status_deep = original_cmd_status_deep
        ctl.cmd_recover_deep = original_cmd_recover_deep

    if failures:
        raise SystemExit("FAIL controller_core_status_collapse_selftest\n- " + "\n- ".join(failures))
    print("PASS controller_core_status_collapse_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
