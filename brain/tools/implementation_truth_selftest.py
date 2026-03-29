#!/usr/bin/env python3
"""Implementation-truth promotion regression selftest."""

from __future__ import annotations

import argparse
import pathlib
import shutil
import tempfile

import me_anna_ctl
from compaction_truth_selftest import install_fake_codex_temporal_directive_harness


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def call_with_payload(func, payload: dict, *, workspace: pathlib.Path):
    original = me_anna_ctl.parse_json_stdin
    effective_payload = dict(payload if isinstance(payload, dict) else {})
    me_anna_ctl.parse_json_stdin = lambda: effective_payload
    try:
        return func(argparse.Namespace(workspace=str(workspace)))
    finally:
        me_anna_ctl.parse_json_stdin = original


def seed_turn_plan(conn, *, turn_id: str, session_key: str, prompt_preview: str = "Implement controller truth promotion.") -> None:
    now = me_anna_ctl.now_iso()
    me_anna_ctl.upsert_turn_plan(
        conn,
        {
            "turnId": turn_id,
            "sessionKey": session_key,
            "agentId": "main",
            "turnMode": "interactive_execute",
            "authorityClass": "safe_mutate",
            "verificationState": me_anna_ctl.VERIFICATION_PENDING,
            "promptHash": me_anna_ctl.text_hash(prompt_preview),
            "promptPreview": prompt_preview,
            "planSummary": prompt_preview,
            "nextAction": "bound the mutation plan and verify prerequisites",
            "recoveryMode": False,
            "createdAt": now,
            "updatedAt": now,
        },
    )


def main() -> int:
    failures: list[str] = []

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="implementation-truth-"))
    session_key = "agent:main:telegram:direct:selftest"
    try:
        conn = me_anna_ctl.connect_db(workspace)
        restore_structured_harness = install_fake_codex_temporal_directive_harness()
        try:
            seed_turn_plan(conn, turn_id="turn-auto-pass", session_key=session_key)
            auto_result = call_with_payload(
                me_anna_ctl.cmd_turn_end,
                {
                    "turnId": "turn-auto-pass",
                    "sessionKey": session_key,
                    "success": True,
                    "prompt": "Implement controller truth promotion.",
                    "assistantText": "Updated me_anna_ctl.py and verified the implementation-truth promotion path.",
                    "toolNames": ["apply_patch"],
                    "dispatches": [
                        {
                            "kind": "body",
                            "status": "pass",
                            "source": "selftest",
                            "preview": "verification artifact recorded",
                            "evidencePaths": ["brain/tools/implementation_truth_selftest.py"],
                        }
                    ],
                    "changedPaths": ["brain/tools/me_anna_ctl.py"],
                    "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                    "implementationTruthSummary": "Verified implementation-truth promotion changed me_anna_ctl.py.",
                },
                workspace=workspace,
            )
            auto_state = me_anna_ctl.load_self_update_acceptance_state(workspace)
            expect(auto_result.get("status") == "PASS", "verified turn-end should pass", failures)
            expect(int(auto_state.get("pendingImplementationTruthCount") or 0) == 1, "verified strict-pack turn-end should auto-create one pending implementation truth", failures)
            latest_pending = auto_state.get("latestPendingImplementationTruth") if isinstance(auto_state.get("latestPendingImplementationTruth"), dict) else {}
            expect(me_anna_ctl.coerce_text(latest_pending.get("sourceMode")) == "turn_end_auto", "auto-created candidate should record turn_end_auto source mode", failures)

            seed_turn_plan(conn, turn_id="turn-auto-skip", session_key=session_key, prompt_preview="Read logs only.")
            skip_result = call_with_payload(
                me_anna_ctl.cmd_turn_end,
                {
                    "turnId": "turn-auto-skip",
                    "sessionKey": session_key,
                    "success": True,
                    "prompt": "Read logs only.",
                    "assistantText": "I inspected the logs.",
                    "toolNames": ["shell_command"],
                    "dispatches": [],
                    "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                },
                workspace=workspace,
            )
            skip_state = me_anna_ctl.load_self_update_acceptance_state(workspace)
            expect(skip_result.get("status") == "PASS", "non-strict turn-end should still return PASS", failures)
            expect(int(skip_state.get("pendingImplementationTruthCount") or 0) == 1, "missing changedPaths should not create a second implementation truth candidate", failures)

            manual_first = me_anna_ctl.draft_implementation_truth_candidate(
                workspace,
                {
                    "summary": "Verified extension dispatch wiring changed brain-autorecall.",
                    "changedPaths": ["vendor/openclaw-src/assets/chrome-extension/options.js"],
                    "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                    "sourceRef": "manual-1",
                },
                source_mode="manual_review",
            )
            manual_second = me_anna_ctl.draft_implementation_truth_candidate(
                workspace,
                {
                    "summary": "Verified extension dispatch wiring changed brain-autorecall again.",
                    "changedPaths": ["vendor/openclaw-src/assets/chrome-extension/options.js"],
                    "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                    "sourceRef": "manual-2",
                },
                source_mode="manual_review",
            )
            superseded_id = me_anna_ctl.coerce_text((manual_first.get("candidate") or {}).get("recordId"))
            superseded_state = me_anna_ctl.load_self_update_acceptance_state(workspace)
            superseded_record = next(
                (
                    item
                    for item in me_anna_ctl.ordered_self_update_acceptance_records(superseded_state)
                    if me_anna_ctl.coerce_text(item.get("recordId")) == superseded_id
                ),
                {},
            )
            expect(me_anna_ctl.coerce_text(manual_first.get("status")) == "PASS", "manual draft should pass with strict pack", failures)
            expect(me_anna_ctl.coerce_text(superseded_record.get("candidateState")) == "superseded", "newer same-scope candidate should supersede older pending candidate", failures)
            expect(me_anna_ctl.coerce_text((manual_second.get("candidate") or {}).get("sourceMode")) == "manual_review", "manual draft should record manual_review source mode", failures)

            accept_workspace = workspace / "accept"
            accept_conn = me_anna_ctl.connect_db(accept_workspace)
            try:
                me_anna_ctl.draft_implementation_truth_candidate(
                    accept_workspace,
                    {
                        "summary": "Verified controller truth promotion changed me_anna_ctl.",
                        "changedPaths": ["brain/tools/me_anna_ctl.py"],
                        "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                        "sourceRef": "accept-1",
                    },
                    source_mode="manual_review",
                )
                phrase_accept_result = call_with_payload(
                    me_anna_ctl.cmd_turn_start,
                    {
                        "sessionKey": session_key,
                        "agentId": "main",
                        "prompt": "accept this implementation truth",
                    },
                    workspace=accept_workspace,
                )
                accepted_state = me_anna_ctl.load_self_update_acceptance_state(accept_workspace)
                expect("Accepted implementation truth" in me_anna_ctl.coerce_text(phrase_accept_result.get("controllerReplyOnly")), "single pending generic accept phrase should return accepted controller notice", failures)
                expect(int(accepted_state.get("pendingImplementationTruthCount") or 0) == 0, "accepting the only pending candidate should clear pending implementation truth count", failures)
                expect(bool(accepted_state.get("latestAcceptedImplementationTruth")), "accepted implementation truth should be surfaced in state", failures)
            finally:
                accept_conn.close()

            multi_workspace = workspace / "multi"
            multi_conn = me_anna_ctl.connect_db(multi_workspace)
            try:
                me_anna_ctl.draft_implementation_truth_candidate(
                    multi_workspace,
                    {
                        "summary": "Verified me_anna_ctl change.",
                        "changedPaths": ["brain/tools/me_anna_ctl.py"],
                        "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                        "sourceRef": "multi-1",
                    },
                    source_mode="manual_review",
                )
                me_anna_ctl.draft_implementation_truth_candidate(
                    multi_workspace,
                    {
                        "summary": "Verified extension change.",
                        "changedPaths": ["vendor/openclaw-src/assets/chrome-extension/options.js"],
                        "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                        "sourceRef": "multi-2",
                    },
                    source_mode="manual_review",
                )
                multi_phrase = call_with_payload(
                    me_anna_ctl.cmd_turn_start,
                    {
                        "sessionKey": session_key,
                        "agentId": "main",
                        "prompt": "accept this implementation truth",
                    },
                    workspace=multi_workspace,
                )
                multi_state = me_anna_ctl.load_self_update_acceptance_state(multi_workspace)
                expect("Multiple implementation truth reviews are pending" in me_anna_ctl.coerce_text(multi_phrase.get("controllerReplyOnly")), "multiple pending candidates should require explicit id", failures)
                expect(int(multi_state.get("pendingImplementationTruthCount") or 0) == 2, "generic phrase must not accept ambiguously when multiple candidates exist", failures)
            finally:
                multi_conn.close()

            rejection_workspace = workspace / "reject"
            reject_conn = me_anna_ctl.connect_db(rejection_workspace)
            try:
                accepted_record = me_anna_ctl.normalize_self_update_acceptance_record(
                    {
                        "recordId": "accepted-old",
                        "status": "accepted",
                        "summary": "Accepted older implementation truth.",
                        "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
                        "candidateState": "accepted",
                        "acceptedAt": me_anna_ctl.now_iso(),
                    }
                )
                pending_record = me_anna_ctl.normalize_self_update_acceptance_record(
                    {
                        "recordId": "pending-new",
                        "status": "pending",
                        "summary": "Pending newer implementation truth.",
                        "promotionKind": me_anna_ctl.IMPLEMENTATION_TRUTH_PROMOTION_KIND,
                        "candidateState": "pending_review",
                        "changedPaths": ["brain/tools/me_anna_ctl.py"],
                        "verificationEvidence": ["brain/tools/implementation_truth_selftest.py"],
                    }
                )
                state = me_anna_ctl.write_self_update_acceptance_state(
                    rejection_workspace,
                    [pending_record, accepted_record],
                    latest_record=pending_record,
                )
                runtime = me_anna_ctl.default_runtime_state({})
                runtime = me_anna_ctl.apply_convergence_runtime_state(runtime, self_update_acceptance_state=state)
                expect(runtime.get("selfModel", {}).get("acceptedSelfUpdateSummary") == "Accepted older implementation truth.", "pending implementation truth must not overwrite accepted self-truth summary", failures)

                reject_phrase = call_with_payload(
                    me_anna_ctl.cmd_turn_start,
                    {
                        "sessionKey": session_key,
                        "agentId": "main",
                        "prompt": "reject this implementation truth",
                    },
                    workspace=rejection_workspace,
                )
                rejected_state = me_anna_ctl.load_self_update_acceptance_state(rejection_workspace)
                latest_pending = rejected_state.get("latestPendingImplementationTruth") if isinstance(rejected_state.get("latestPendingImplementationTruth"), dict) else {}
                expect("Rejected implementation truth" in me_anna_ctl.coerce_text(reject_phrase.get("controllerReplyOnly")), "reject phrase should return rejected controller notice", failures)
                expect(not latest_pending, "rejected candidate should no longer remain pending", failures)
                runtime_after_reject = me_anna_ctl.apply_convergence_runtime_state(me_anna_ctl.default_runtime_state({}), self_update_acceptance_state=rejected_state)
                expect(runtime_after_reject.get("selfModel", {}).get("acceptedSelfUpdateSummary") == "Accepted older implementation truth.", "rejecting pending implementation truth must leave accepted self-truth unchanged", failures)
            finally:
                reject_conn.close()
        finally:
            restore_structured_harness()
            conn.close()
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS implementation_truth_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
