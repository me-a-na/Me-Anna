#!/usr/bin/env python3
"""Static audit-closure selftest for me_anna_ctl_core."""

from __future__ import annotations

import ast
import pathlib

import me_anna_ctl_core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def top_level_functions(module: ast.Module) -> dict[str, list[ast.FunctionDef | ast.AsyncFunctionDef]]:
    out: dict[str, list[ast.FunctionDef | ast.AsyncFunctionDef]] = {}
    for node in module.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.setdefault(node.name, []).append(node)
    return out


def function_body_text(lines: list[str], fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    if not fn.body:
        return ""
    return "\n".join(lines[fn.body[0].lineno - 1 : fn.body[-1].end_lineno]).strip()


def main() -> int:
    failures: list[str] = []
    source_path = pathlib.Path(me_anna_ctl_core.__file__)
    source_text = source_path.read_text(encoding="utf-8")
    module = ast.parse(source_text)
    lines = source_text.splitlines()
    functions = top_level_functions(module)

    for name in [
        "architect_existing_paths",
        "architect_latest_matching_path",
        "architect_restore_snapshot",
        "cmd_outbound_action_review",
        "cmd_outbound_action_reconcile",
    ]:
        expect(len(functions.get(name, [])) == 1, f"{name} should have exactly one top-level definition", failures)

    maybe_consult = functions.get("maybe_consult_backvoice", [None])[0]
    reconcile = functions.get("cmd_outbound_action_reconcile", [None])[0]
    if maybe_consult is None:
        failures.append("maybe_consult_backvoice should exist")
    else:
        top_returns = [idx for idx, stmt in enumerate(maybe_consult.body) if isinstance(stmt, ast.Return)]
        expect(top_returns == [len(maybe_consult.body) - 1], "maybe_consult_backvoice should end with one final top-level return and no dead tail after it", failures)
    if reconcile is None:
        failures.append("cmd_outbound_action_reconcile should exist")
    else:
        top_returns = [idx for idx, stmt in enumerate(reconcile.body) if isinstance(stmt, ast.Return)]
        expect(top_returns == [len(reconcile.body) - 1], "cmd_outbound_action_reconcile should be a thin wrapper with one final top-level return", failures)

    expect("_build_parser_input(" in source_text, "shared parser-input helper should exist", failures)
    expect("_default_operator_directive_subject_policy(" in source_text, "shared directive-subject default helper should exist", failures)
    expect("_normalize_delivery_notice(" in source_text, "shared delivery-notice normalizer should exist", failures)
    expect("_load_openclaw_config_payload(" in source_text, "shared OpenClaw config loader should exist", failures)

    exact_pairs = [
        ("build_directive_parse_input", "build_consult_parse_input"),
        ("default_operator_directive_reply_style", "default_operator_directive_behavior_policy"),
        ("normalize_healing_notice", "normalize_failover_notice"),
        ("load_openclaw_profile_config", "load_openclaw_config"),
    ]
    for left_name, right_name in exact_pairs:
        left = functions.get(left_name, [None])[0]
        right = functions.get(right_name, [None])[0]
        if left is None or right is None:
            failures.append(f"{left_name} and {right_name} should both exist")
            continue
        expect(
            function_body_text(lines, left) != function_body_text(lines, right),
            f"{left_name} and {right_name} should no longer be exact-body duplicates",
            failures,
        )

    notice_payload = {
        "messageId": "msg-1",
        "deliveryStatus": "queued",
        "channel": "telegram",
        "summary": "This is a long delivery notice summary that should normalize cleanly without changing the delivery fields.",
        "createdAt": "2026-04-13T12:00:00Z",
        "sentAt": "2026-04-13T12:01:00Z",
    }
    healing_notice = me_anna_ctl_core.normalize_healing_notice(notice_payload)
    failover_notice = me_anna_ctl_core.normalize_failover_notice(notice_payload)
    expect(healing_notice == failover_notice, "healing and failover notice wrappers should normalize through the same shared payload shape", failures)
    expect(
        healing_notice.get("summary") == me_anna_ctl_core.normalize_preview(notice_payload.get("summary"), 220),
        "shared delivery-notice normalizer should preserve the normalized summary contract",
        failures,
    )

    if failures:
        raise SystemExit("FAIL me_anna_ctl_core_audit_closure_selftest\n- " + "\n- ".join(failures))
    print("PASS me_anna_ctl_core_audit_closure_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
