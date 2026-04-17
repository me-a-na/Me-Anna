#!/usr/bin/env python3
"""Focused selftest for immediate active operator directive writes."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-operator-directive-writer-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        contract = {
            "overrideType": "operator_command",
            "targetDomain": "execution",
            "mustExecute": True,
            "writerKey": "operator_directive",
            "normalizedStatements": ["reply in bullet points from now on"],
            "sourceActId": "a1",
        }
        result = core.apply_operator_directive_write(
            workspace,
            contract,
            session_key="agent:main:test-directive",
            source_turn_id="turn-directive-1",
            source_ref="prompt-directive-1",
        )
        state = core.load_operator_directives_state(workspace)
        active = state.get("activeDirectives") if isinstance(state.get("activeDirectives"), list) else []
        first = active[0] if active else {}
        expect(core.coerce_text(result.get("status")) == "PASS", "directive writer should succeed", failures)
        expect(bool(active), "directive writer should activate a directive immediately", failures)
        expect(core.coerce_text(first.get("status")) == "active", "directive record should be active", failures)
        expect(core.coerce_text(first.get("domain")) == "interaction_style", "directive writer should preserve the derived interaction_style domain", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL operator_directive_writer_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_directive_writer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
