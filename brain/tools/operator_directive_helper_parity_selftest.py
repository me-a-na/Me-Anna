#!/usr/bin/env python3
"""Focused selftest for helper-path parity on directive mutation."""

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
    tmp = tempfile.mkdtemp(prefix="me-anna-directive-parity-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        drafted = core.draft_operator_directive_candidate(
            workspace,
            prompt="reply in bullet points from now on",
            session_key="agent:main:test-directive-parity",
            turn_id="turn-directive-draft-1",
        )
        candidate = drafted.get("candidate") if isinstance(drafted.get("candidate"), dict) else {}
        directive_id = core.coerce_text(candidate.get("directiveId"))
        helper_result = core.resolve_operator_directive_phrase(
            workspace,
            f"accept directive {directive_id}",
            source_turn_id="turn-directive-accept-1",
            session_key="agent:main:test-directive-parity",
        )
        direct_result = core.apply_operator_directive_decision_by_id(
            workspace,
            directive_id,
            "accept",
            source_turn_id="turn-directive-accept-2",
        )
        helper_record = helper_result.get("record") if isinstance(helper_result.get("record"), dict) else {}
        direct_record = direct_result.get("record") if isinstance(direct_result.get("record"), dict) else {}
        expect(bool(directive_id), "drafted directive should produce an id", failures)
        expect(core.coerce_text(helper_record.get("status")) == "active", "helper phrase path should activate the directive", failures)
        expect(core.coerce_text(direct_record.get("directiveId")) == directive_id, "direct reducer should target the same directive id", failures)
        expect(core.coerce_text(direct_result.get("reason")) in {"operator_directive_accepted", "directive_not_mutated"}, "direct reducer should use the canonical directive mutation result", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL operator_directive_helper_parity_selftest\n- " + "\n- ".join(failures))
    print("PASS operator_directive_helper_parity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
