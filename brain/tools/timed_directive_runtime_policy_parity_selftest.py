#!/usr/bin/env python3
"""Focused selftest for timed directive parity onto the runtime-policy writer."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core
import me_anna_due_tasks
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def timed_runtime_policy_proposal(start_at: str, end_at: str) -> dict[str, object]:
    return {
        "proposalClass": "directive_candidate",
        "directiveDomain": "bounded_runtime_authority",
        "directiveSubjectKey": "runtime:thinking_default",
        "directiveDurationKind": "until_revoked",
        "directiveExpiresAt": "",
        "triggerKind": "absolute_time",
        "windowStartAt": start_at,
        "windowEndAt": end_at,
        "operatorSummary": "At the scheduled time, switch the default thinking level to xhigh.",
        "canonicalRestatement": "From the scheduled time onward, use xhigh as the default thinking level.",
        "whyNow": "Operator requested a future runtime-policy change.",
        "confidence": 0.93,
    }


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-timed-runtime-parity-")
    conn = None
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        conn = core.connect_db(workspace)
        now_dt = me_anna_temporal_law.now_dt()
        start_at = (now_dt + me_anna_temporal_law.timedelta(minutes=2)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        end_at = (now_dt + me_anna_temporal_law.timedelta(minutes=3)).replace(microsecond=0).isoformat().replace("+00:00", "Z")

        committed = core.commit_structured_timed_directive_candidate(
            workspace,
            timed_runtime_policy_proposal(start_at, end_at),
            prompt="tomorrow at 9, from then on use xhigh as your thinking default",
            session_key="agent:main:test-timed-runtime",
            turn_id="turn-timed-runtime-1",
        )
        packet = committed.get("packet") if isinstance(committed.get("packet"), dict) else {}
        intent = committed.get("intent") if isinstance(committed.get("intent"), dict) else {}
        execution = core.execute_due_task_packet(
            conn,
            workspace,
            {},
            intent,
            source_ref="timed_runtime_policy_parity_selftest",
        )
        runtime_policy_state = core.load_runtime_policy_overrides_state(workspace)
        runtime_active = runtime_policy_state.get("activeOverrides") if isinstance(runtime_policy_state.get("activeOverrides"), list) else []
        directives_state = core.load_operator_directives_state(workspace)
        active_directives = directives_state.get("activeDirectives") if isinstance(directives_state.get("activeDirectives"), list) else []
        due_task_state = me_anna_due_tasks.load_due_task_state(workspace)
        due_entry = next(
            (
                item
                for item in (due_task_state.get("entries") if isinstance(due_task_state.get("entries"), list) else [])
                if isinstance(item, dict) and core.coerce_text(item.get("packetId")) == core.coerce_text(packet.get("packetId"))
            ),
            {},
        )

        expect(core.coerce_text(committed.get("status")) == "PASS", "timed runtime-policy directive should commit", failures)
        expect(core.coerce_text(execution.get("status")) == "PASS", "timed runtime-policy directive should execute successfully", failures)
        expect(core.coerce_text(execution.get("reason")) == "runtime_policy_override_applied", "due-task execution should route runtime-domain directives to runtime_policy", failures)
        expect(core.coerce_text(((execution.get("runtimePolicyRecord") or {}) if isinstance(execution.get("runtimePolicyRecord"), dict) else {}).get("subjectKey")) == "runtime:thinking_default", "executed runtime policy override should target thinking_default", failures)
        expect(bool(runtime_active), "timed runtime-policy directive should activate a runtime override", failures)
        expect(not active_directives, "timed runtime-policy directive should not create an active ordinary directive", failures)
        expect(str(core.RUNTIME_POLICY_OVERRIDES_STATE_REL) in list(due_entry.get("proofRefs") or []), "due-task proof should point at runtime policy override state", failures)
    finally:
        if conn is not None:
            conn.close()
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL timed_directive_runtime_policy_parity_selftest\n- " + "\n- ".join(failures))
    print("PASS timed_directive_runtime_policy_parity_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
