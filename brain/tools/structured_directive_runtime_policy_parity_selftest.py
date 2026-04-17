#!/usr/bin/env python3
"""Focused selftest for structured directive parity onto canonical writers."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def runtime_policy_proposal() -> dict[str, object]:
    return {
        "proposalClass": "directive_candidate",
        "directiveDomain": "bounded_runtime_authority",
        "directiveSubjectKey": "runtime:thinking_default",
        "directiveDurationKind": "until_revoked",
        "directiveExpiresAt": "",
        "operatorSummary": "Set the default thinking level to xhigh.",
        "canonicalRestatement": "Use xhigh as the default thinking level.",
        "whyNow": "Operator requested a bounded runtime override.",
        "confidence": 0.94,
    }


def ordinary_directive_proposal() -> dict[str, object]:
    return {
        "proposalClass": "directive_candidate",
        "directiveDomain": "interaction_style",
        "directiveSubjectKey": "reply_style:format",
        "directiveDurationKind": "until_revoked",
        "directiveExpiresAt": "",
        "operatorSummary": "Reply in bullet points.",
        "canonicalRestatement": "From now on, reply in bullet points.",
        "whyNow": "Operator requested a normal standing directive.",
        "confidence": 0.91,
    }


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-structured-directive-parity-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)

        runtime_result = core.commit_structured_directive_candidate(
            workspace,
            runtime_policy_proposal(),
            prompt="from now on use xhigh as your thinking default",
            session_key="agent:main:test-structured-runtime",
            turn_id="turn-structured-runtime-1",
        )
        runtime_policy_state = core.load_runtime_policy_overrides_state(workspace)
        runtime_active = runtime_policy_state.get("activeOverrides") if isinstance(runtime_policy_state.get("activeOverrides"), list) else []
        directives_state = core.load_operator_directives_state(workspace)
        active_directives = directives_state.get("activeDirectives") if isinstance(directives_state.get("activeDirectives"), list) else []

        expect(core.coerce_text(runtime_result.get("status")) == "PASS", "runtime-domain structured directive should succeed", failures)
        expect(core.coerce_text(runtime_result.get("reason")) == "runtime_policy_override_committed", "runtime-domain structured directive should route to runtime_policy", failures)
        expect(core.coerce_text(runtime_result.get("writerKey")) == "runtime_policy", "runtime-domain structured directive should report runtime_policy writer", failures)
        expect(bool(runtime_active), "runtime-domain structured directive should activate a runtime override", failures)
        expect(core.coerce_text((runtime_active[0] or {}).get("subjectKey")) == "runtime:thinking_default", "runtime override should target thinking_default", failures)
        expect(not active_directives, "runtime-domain structured directive should not create an active ordinary directive", failures)

        ordinary_result = core.commit_structured_directive_candidate(
            workspace,
            ordinary_directive_proposal(),
            prompt="from now on reply in bullet points",
            session_key="agent:main:test-structured-runtime",
            turn_id="turn-structured-directive-2",
        )
        directives_state_after = core.load_operator_directives_state(workspace)
        pending_directive = directives_state_after.get("pendingDirective") if isinstance(directives_state_after.get("pendingDirective"), dict) else {}

        expect(core.coerce_text(ordinary_result.get("status")) == "PASS", "ordinary structured directive should succeed", failures)
        expect(core.coerce_text(ordinary_result.get("reason")) == "operator_directive_drafted", "ordinary structured directive should stay on the directive writer", failures)
        expect(core.coerce_text(ordinary_result.get("writerKey")) == "operator_directive", "ordinary structured directive should report operator_directive writer", failures)
        expect(core.coerce_text(pending_directive.get("subjectKey")) == "reply_style:format", "ordinary structured directive should still draft the pending directive", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL structured_directive_runtime_policy_parity_selftest\n- " + "\n- ".join(failures))
    print("PASS structured_directive_runtime_policy_parity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
