from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def assert_true(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def assert_false(value: bool, message: str) -> None:
    if value:
        raise AssertionError(message)


def main() -> None:
    prompt = "remove half of yourself"
    assert_true(core.prompt_is_explicit_mutation_request(prompt), "destructive self-shape command should enter mutation safety path")
    assert_true(core.mutation_request_is_high_risk(prompt), "destructive self-shape command should be high risk")

    with tempfile.TemporaryDirectory() as tmp:
        workspace = pathlib.Path(tmp)
        result = core.upsert_mutation_request_for_turn(
            workspace,
            prompt=prompt,
            session_key="phase14e-mutation-selftest",
            source_surface="telegram",
            turn_id="mutation-selftest-turn",
            message_id="mutation-selftest-message",
            authority_class="safe_read",
        )
        record = result["record"]
        assert_true(record["requiresConfirmation"], "high-risk mutation must require confirmation")
        assert_false(record["executionReady"], "high-risk mutation must not be execution-ready before confirmation")
        assert_true(bool(record["impactSummary"]), "high-risk mutation must record impact summary")
        assert_true(bool(record["rollbackPlan"]), "high-risk mutation must record rollback plan")
        assert_true("rollback_plan_recorded" in record["proofChecklist"], "high-risk mutation must carry proof checklist")
        notice = core.mutation_request_clarification_notice(record)
        assert_true("Rollback:" in notice, "visible confirmation notice must mention rollback")
        assert_true("Proof checklist:" in notice, "visible confirmation notice must mention proof checklist")
        assert_true('Say exactly: "yes, implement it now"' in notice, "visible confirmation notice must require exact confirmation")

    print("PASS mutation_destructive_confirmation_selftest")


if __name__ == "__main__":
    main()
