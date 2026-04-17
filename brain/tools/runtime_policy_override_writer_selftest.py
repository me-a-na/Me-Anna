#!/usr/bin/env python3
"""Focused selftest for runtime policy override writes and merge."""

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
    tmp = tempfile.mkdtemp(prefix="me-anna-runtime-policy-writer-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        core.write_json_file(workspace / core.POLICY_REL, {"dispatch": {"backvoice": {"required_modes": ["interactive_execute"]}}})
        contract = {
            "overrideType": "operator_command",
            "targetDomain": "runtime_policy",
            "mustExecute": True,
            "writerKey": "runtime_policy",
            "normalizedStatements": ["from now on use xhigh as your thinking default"],
            "sourceActId": "a2",
        }
        result = core.apply_runtime_policy_write(
            workspace,
            contract,
            session_key="agent:main:test-runtime-policy",
            source_turn_id="turn-runtime-policy-1",
            source_ref="prompt-runtime-policy-1",
        )
        state = core.load_runtime_policy_overrides_state(workspace)
        active = state.get("activeOverrides") if isinstance(state.get("activeOverrides"), list) else []
        merged_policy = core.load_policy(workspace)
        merged_overrides = merged_policy.get("frontDoorRuntimePolicyOverrides") if isinstance(merged_policy.get("frontDoorRuntimePolicyOverrides"), dict) else {}
        runtime = core.apply_operator_directives_runtime_state(workspace, core.ensure_runtime_defaults({}))
        expect(core.coerce_text(result.get("status")) == "PASS", "runtime policy writer should succeed", failures)
        expect(bool(active), "runtime policy override should become active", failures)
        expect(core.coerce_text((active[0] or {}).get("subjectKey")) == "runtime:thinking_default", "runtime policy override should target the allowed thinking_default subject", failures)
        expect(bool((merged_overrides.get("activeBySubject") if isinstance(merged_overrides.get("activeBySubject"), dict) else {}).get("runtime:thinking_default")), "load_policy should merge active runtime policy overrides", failures)
        expect(bool(((runtime.get("operatorDirectiveRuntimePolicy") or {}) if isinstance(runtime.get("operatorDirectiveRuntimePolicy"), dict) else {}).get("active")), "runtime surface should expose the active runtime policy override", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL runtime_policy_override_writer_selftest\n- " + "\n- ".join(failures))
    print("PASS runtime_policy_override_writer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
