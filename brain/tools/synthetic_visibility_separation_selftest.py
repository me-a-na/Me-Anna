#!/usr/bin/env python3
"""Synthetic origin / visibility separation selftest."""

from __future__ import annotations

import argparse
import pathlib
import sqlite3
import tempfile
from datetime import timedelta

import me_anna_11d
import me_anna_ctl_core
import me_anna_due_tasks
import me_anna_internal_events
import me_anna_outbound_actions
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthetic visibility separation selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="synthetic-visibility-") as temp_dir:
        workspace = pathlib.Path(temp_dir)
        conn = me_anna_ctl_core.connect_db(workspace)
        conn.row_factory = sqlite3.Row
        try:
            for table in ("turn_plans", "idle_deliberation_queue", "operator_messages"):
                columns = {str(row["name"]) for row in conn.execute(f"PRAGMA table_info({table});").fetchall()}
                expect({"origin_class", "visibility_class", "origin_ref"} <= columns, f"{table} should have synthetic visibility columns", failures)

            operator_turn_anchor = me_anna_ctl_core.now_iso()
            synthetic_turn_anchor = (
                me_anna_ctl_core.now_utc() + timedelta(seconds=1)
            ).isoformat().replace("+00:00", "Z")
            me_anna_ctl_core.upsert_turn_plan(
                conn,
                {
                    "turnId": "turn-operator-001",
                    "sessionKey": "agent:main:test-operator",
                    "agentId": "main",
                    "turnMode": "interactive_execute",
                    "authorityClass": "safe_prepare",
                    "verificationState": "pending",
                    "promptHash": "operator-hash",
                    "promptPreview": "real operator turn",
                    "planSummary": "real operator turn",
                    "nextAction": "answer the user directly",
                    "recoveryMode": False,
                    "createdAt": operator_turn_anchor,
                    "updatedAt": operator_turn_anchor,
                },
            )
            me_anna_ctl_core.upsert_turn_plan(
                conn,
                {
                    "turnId": "turn-synth-001",
                    "sessionKey": "agent:main:synthetic-acceptance",
                    "agentId": "main",
                    "turnMode": "interactive_execute",
                    "authorityClass": "safe_prepare",
                    "verificationState": "pending",
                    "promptHash": "synthetic-hash",
                    "promptPreview": "synthetic acceptance turn",
                    "planSummary": "synthetic acceptance turn",
                    "nextAction": "do nothing",
                    "recoveryMode": False,
                    "originClass": "synthetic_acceptance",
                    "visibilityClass": "hidden_synthetic",
                    "originRef": "synthetic_turn_acceptance",
                    "createdAt": synthetic_turn_anchor,
                    "updatedAt": synthetic_turn_anchor,
                },
            )
            latest_normal = me_anna_ctl_core.latest_visible_turn_plan(conn)
            latest_with_synth = me_anna_ctl_core.latest_visible_turn_plan(conn, include_synthetic=True)
            expect(str(latest_normal["turn_id"]) == "turn-operator-001", "hidden synthetic turn should not become latest visible turn by default", failures)
            expect(str(latest_with_synth["turn_id"]) == "turn-synth-001", "include_synthetic should expose the synthetic latest turn", failures)

            synthetic_queue = me_anna_ctl_core.record_idle_queue_item(
                conn,
                {
                    "reflectionId": "refl-synth-001",
                    "sessionKey": "agent:main:synthetic-acceptance",
                    "mode": "dream",
                    "title": "Synthetic queue item",
                    "summary": "synthetic queue summary",
                    "originClass": "synthetic_acceptance",
                    "visibilityClass": "hidden_synthetic",
                    "originRef": "synthetic_queue_acceptance",
                },
                "important",
                {"actionId": "synthetic-action-queue"},
                ["brain/_state/test.json"],
            )
            queue_item = me_anna_ctl_core.fetch_idle_queue_item(conn, str(synthetic_queue.get("queueId") or "")) or {}
            expect(str(queue_item.get("visibilityClass") or "") == "hidden_synthetic", "synthetic queue item should persist hidden_synthetic visibility", failures)
            me_anna_ctl_core.create_operator_message(
                conn,
                workspace,
                queue_item,
                "important",
                "Synthetic operator message",
                "synthetic message body",
                "synthetic why now",
                "synthetic next action",
                "telegram",
                "",
                "",
                [],
            )
            recent_normal = me_anna_ctl_core.recent_operator_messages(conn, limit=6)
            recent_with_synth = me_anna_ctl_core.recent_operator_messages(conn, limit=6, include_synthetic=True)
            expect(int(recent_normal.get("pendingCount") or 0) == 0, "hidden synthetic operator messages should not count as pending by default", failures)
            expect(int(recent_with_synth.get("pendingCount") or 0) == 1, "include_synthetic should expose hidden synthetic operator messages", failures)
            synthetic_11d_notice = me_anna_ctl_core.emit_11d_operator_notice(
                conn,
                workspace,
                session_key="agent:main:synthetic-acceptance",
                title="11D candidate: synthetic",
                message="synthetic-origin 11D notice",
                why_now="synthetic guardrail test",
                next_action="do not surface this normally",
                evidence_paths=["brain/_state/learning/candidates/test.json"],
                origin_class="synthetic_acceptance",
                visibility_class="internal_only",
                origin_ref="synthetic_11d_notice_acceptance",
            )
            internal_state = me_anna_internal_events.load_state(workspace)
            expect(str(synthetic_11d_notice.get("visibilityClass") or "") == "hidden_synthetic", "synthetic-origin 11D notices should be forced hidden even if the caller passes internal_only", failures)
            recent_after_notice = me_anna_ctl_core.recent_operator_messages(conn, limit=12)
            recent_after_notice_with_synth = me_anna_ctl_core.recent_operator_messages(conn, limit=12, include_synthetic=True)
            expect(int(recent_after_notice.get("pendingCount") or 0) == 0, "synthetic-origin 11D notices should not increase normal pending operator-message totals", failures)
            expect(int(recent_after_notice_with_synth.get("pendingCount") or 0) == int(recent_with_synth.get("pendingCount") or 0), "synthetic-origin 11D notices should not create operator-message rows even in synthetic-inclusive review", failures)
            expect(str(synthetic_11d_notice.get("deliveryStatus") or "") == "suppressed", "synthetic-origin 11D notices should be suppressed into internal events", failures)
            expect(str(synthetic_11d_notice.get("internalEventId") or "") == str(internal_state.get("latestEventId") or ""), "synthetic-origin 11D notices should record an internal event", failures)
            expect(not bool((((internal_state.get("latestEvent") or {}) if isinstance(internal_state.get("latestEvent"), dict) else {}).get("operatorVisible"))), "synthetic-origin internal events should remain non-operator-visible", failures)

            me_anna_ctl_core.update_idle_queue_item(
                conn,
                str(synthetic_queue.get("queueId") or ""),
                state="pending_main",
            )
            pending_reviews_normal = me_anna_ctl_core.pending_main_reviews(conn, limit=6)
            pending_reviews_with_synth = me_anna_ctl_core.pending_main_reviews(conn, limit=6, include_synthetic=True)
            expect(len(pending_reviews_normal) == 0, "hidden synthetic pending_main queue items should be hidden by default", failures)
            expect(len(pending_reviews_with_synth) == 1, "include_synthetic should expose hidden synthetic pending_main queue items", failures)

            synthetic_action_result = me_anna_outbound_actions.ingest_explicit_request(
                workspace,
                prompt="send me 1 message after 4 minutes from this one",
                session_key="agent:main:synthetic-acceptance",
                source_turn_id="turn-synth-action-001",
                directives_state={},
                permission_override=True,
                origin_class="synthetic_acceptance",
                visibility_class="hidden_synthetic",
                origin_ref="synthetic_outbound_acceptance",
            )
            synthetic_action = synthetic_action_result.get("action") if isinstance(synthetic_action_result.get("action"), dict) else {}
            expect(bool(str(synthetic_action.get("actionId") or "")), "synthetic outbound action should still be stored", failures)
            outbound_normal = me_anna_outbound_actions.build_runtime_state(
                workspace,
                directives_state={},
                reciprocity_state={},
                include_synthetic=False,
            )
            outbound_with_synth = me_anna_outbound_actions.build_runtime_state(
                workspace,
                directives_state={},
                reciprocity_state={},
                include_synthetic=True,
            )
            expect(not bool((outbound_normal.get("activeOutboundAction") or {})), "hidden synthetic outbound actions should not become active by default", failures)
            expect(str(((outbound_with_synth.get("activeOutboundAction") or {}) if isinstance(outbound_with_synth.get("activeOutboundAction"), dict) else {}).get("actionId") or "") == str(synthetic_action.get("actionId") or ""), "include_synthetic should expose synthetic outbound actions", failures)
            normal_action_ids = {
                str(item.get("actionId") or "")
                for item in (((outbound_normal.get("outboundActionState") or {}) if isinstance(outbound_normal.get("outboundActionState"), dict) else {}).get("actions") or [])
                if isinstance(item, dict)
            }
            expect(str(synthetic_action.get("actionId") or "") not in normal_action_ids, "hidden synthetic outbound actions should not leak through outboundActionState.actions", failures)

            me_anna_temporal_law.sync_outbound_action(workspace, synthetic_action, source_ref="synthetic_visibility_selftest")
            me_anna_due_tasks.sync_message_due_task_from_action(workspace, synthetic_action, source_ref="synthetic_visibility_selftest")
            temporal_runtime_normal = me_anna_temporal_law.build_runtime_state(workspace, runtime={}, include_synthetic=False)
            temporal_runtime_with_synth = me_anna_temporal_law.build_runtime_state(workspace, runtime={}, include_synthetic=True)
            expect(not bool((temporal_runtime_normal.get("nextDueTemporalIntent") or {})), "hidden synthetic temporal intents should not become next due by default", failures)
            expect(bool((temporal_runtime_with_synth.get("nextDueTemporalIntent") or {})), "include_synthetic should expose hidden synthetic temporal intents", failures)
            due_runtime = me_anna_due_tasks.build_runtime_state(workspace)
            due_packet_ids = {
                str(item.get("packetId") or "")
                for item in (((due_runtime.get("deferredDueTaskState") or {}) if isinstance(due_runtime.get("deferredDueTaskState"), dict) else {}).get("entries") or [])
                if isinstance(item, dict)
            }
            synthetic_packet_id = str((me_anna_due_tasks.build_message_due_task_packet_from_action(synthetic_action) or {}).get("packetId") or "")
            expect(synthetic_packet_id not in due_packet_ids, "hidden synthetic due-task entries should not appear in normal deferredDueTaskState.entries", failures)
            awareness_normal = me_anna_temporal_law.refresh_temporal_awareness_state(workspace, source_trigger="synthetic_visibility_selftest", source_ref="normal")
            awareness_with_synth = me_anna_temporal_law.refresh_temporal_awareness_state(workspace, source_trigger="synthetic_visibility_selftest", source_ref="include", include_synthetic=True)
            expect(int(awareness_normal.get("queuedOperatorMessageCount") or 0) == 0, "temporal awareness should hide hidden synthetic queued message count by default", failures)
            expect(
                int(awareness_with_synth.get("queuedOperatorMessageCount") or 0) == int(recent_after_notice_with_synth.get("pendingCount") or 0),
                "include_synthetic temporal awareness should expose the same hidden synthetic queued-message count as operator-message review",
                failures,
            )

            me_anna_ctl_core.append_lane_lifecycle_event(
                workspace,
                "main",
                {
                    "eventType": "main_turn_started",
                    "sessionKey": "agent:main:real-operator",
                    "turnId": "turn-real-main",
                    "turnMode": "interactive_execute",
                    "authorityClass": "safe_prepare",
                    "verificationState": "pending",
                    "sourceRef": "turn-real-main",
                    "summary": "Real operator turn",
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "originRef": "real_turn",
                },
            )
            me_anna_ctl_core.append_lane_lifecycle_event(
                workspace,
                "main",
                {
                    "eventType": "main_turn_started",
                    "sessionKey": "agent:main:synthetic-acceptance",
                    "turnId": "turn-synth-main",
                    "turnMode": "interactive_execute",
                    "authorityClass": "safe_prepare",
                    "verificationState": "pending",
                    "sourceRef": "turn-synth-main",
                    "summary": "Synthetic operator turn",
                    "originClass": "synthetic_acceptance",
                    "visibilityClass": "hidden_synthetic",
                    "originRef": "synthetic_lane_turn",
                },
            )
            main_lifecycle = me_anna_ctl_core.load_lane_lifecycle_state(workspace, "main")
            expect(str(((main_lifecycle.get("latestEvent") or {}) if isinstance(main_lifecycle.get("latestEvent"), dict) else {}).get("turnId") or "") == "turn-real-main", "hidden synthetic lane lifecycle events should not become the latest visible main event", failures)

            hidden_candidate = {
                "candidateId": "11dcand-hidden-synth",
                "status": "canary_active",
                "candidateClass": "consult_taxonomy_overlay",
                "targetSubsystem": "consult_classifier",
                "summary": "synthetic candidate",
                "managedBy11D": True,
                "authorityClass": "scoped_apply_canary",
                "originClass": "synthetic_acceptance",
                "visibilityClass": "hidden_synthetic",
                "originRef": "synthetic_learning",
            }
            me_anna_11d.write_registry_state(workspace, {"entries": [hidden_candidate]})
            me_anna_11d.write_canary_state(workspace, {"runs": [hidden_candidate]})
            me_anna_11d.write_experiment_queue(workspace, {"items": [hidden_candidate]})
            learning_runtime = me_anna_11d.build_runtime_state(workspace)
            expect(not bool((learning_runtime.get("activeLearningCandidate") or {})), "hidden synthetic 11D candidates should not become activeLearningCandidate in normal runtime", failures)
            expect(len(((learning_runtime.get("learningRegistryState") or {}) if isinstance(learning_runtime.get("learningRegistryState"), dict) else {}).get("entries") or []) == 0, "hidden synthetic 11D registry entries should be hidden from normal runtime", failures)
            expect(len(((learning_runtime.get("experimentQueue") or {}) if isinstance(learning_runtime.get("experimentQueue"), dict) else {}).get("items") or []) == 0, "hidden synthetic 11D experiment queue items should be hidden from normal runtime", failures)

            me_anna_ctl_core.write_semantic_control_rollout_state(
                workspace,
                {
                    "lastConsultSemanticParse": {
                        "consult_class": "routine",
                        "consult_target": "none",
                        "anchor_text_or_none": "synthetic acceptance hello",
                        "originClass": "synthetic_acceptance",
                        "visibilityClass": "hidden_synthetic",
                        "originRef": "synthetic_semantic",
                    },
                    "consultShadowComparison": {
                        "matched": False,
                        "reason": "synthetic mismatch",
                        "promptPreview": "synthetic acceptance hello",
                        "originClass": "synthetic_acceptance",
                        "visibilityClass": "hidden_synthetic",
                        "originRef": "synthetic_semantic",
                    },
                    "recentMismatches": [
                        {
                            "matched": False,
                            "reason": "synthetic mismatch",
                            "promptPreview": "synthetic acceptance hello",
                            "originClass": "synthetic_acceptance",
                            "visibilityClass": "hidden_synthetic",
                            "originRef": "synthetic_semantic",
                        }
                    ],
                },
            )
            me_anna_ctl_core.write_consult_taxonomy_registry(
                workspace,
                {
                    "families": [
                        {
                            "familyKey": "synthetic-acceptance-hello",
                            "classKey": "routine",
                            "status": "canonical",
                            "displayName": "Synthetic Acceptance Hello",
                            "canonicalPrompts": ["synthetic acceptance hello"],
                            "originClass": "synthetic_acceptance",
                            "visibilityClass": "hidden_synthetic",
                            "originRef": "synthetic_consult_family",
                        }
                    ]
                },
            )
            me_anna_ctl_core.write_consult_family_candidates_state(
                workspace,
                {
                    "candidates": [
                        {
                            "candidateId": "consult-family-hidden-synth",
                            "proposedClass": "routine",
                            "proposedFamilyKey": "synthetic-acceptance-hello",
                            "proposedFamilyName": "Synthetic Acceptance Hello",
                            "reviewStatus": "pending_review",
                            "examplePrompts": ["synthetic acceptance hello"],
                            "sourceAuditRefs": ["synthetic-audit"],
                            "originClass": "synthetic_acceptance",
                            "visibilityClass": "hidden_synthetic",
                            "originRef": "synthetic_consult_family",
                        }
                    ]
                },
            )
            semantic_runtime = me_anna_ctl_core.apply_semantic_control_runtime_state(workspace, {"selfModel": {}})
            semantic_runtime = me_anna_ctl_core.apply_consult_family_active_learning_runtime_state(workspace, semantic_runtime)
            expect(not bool((semantic_runtime.get("lastConsultSemanticParse") or {})), "hidden synthetic semantic consult parses should be hidden from normal runtime", failures)
            expect(not bool((semantic_runtime.get("consultShadowComparison") or {})), "hidden synthetic consult shadow comparisons should be hidden from normal runtime", failures)
            expect(len((((semantic_runtime.get("consultFamilyCandidatesState") or {}) if isinstance(semantic_runtime.get("consultFamilyCandidatesState"), dict) else {}).get("candidates") or [])) == 0, "hidden synthetic consult-family candidates should be hidden from normal runtime", failures)
            expect(len((((semantic_runtime.get("consultTaxonomyRegistry") or {}) if isinstance(semantic_runtime.get("consultTaxonomyRegistry"), dict) else {}).get("families") or [])) == 0, "hidden synthetic consult-taxonomy families should be hidden from normal runtime", failures)

            runtime = {"focusedOutboundAction": synthetic_action, "focusedOutboundProof": {}, "focusedOutboundBlockedReason": ""}
            runtime = me_anna_ctl_core.apply_outbound_action_runtime_state(workspace, runtime, include_synthetic=False)
            expect(not bool((runtime.get("focusedOutboundAction") or {})), "normal runtime refresh should clear hidden synthetic focused outbound residue", failures)

            review_normal = me_anna_ctl_core.run_temporal_law_review(workspace, include_synthetic=False)
            review_with_synth = me_anna_ctl_core.run_temporal_law_review(workspace, include_synthetic=True)
            expect(not bool((review_normal.get("activeOutboundAction") or {})), "outbound-action-review should hide hidden synthetic actions by default", failures)
            expect(bool((review_with_synth.get("activeOutboundAction") or {})), "outbound-action-review include_synthetic should expose hidden synthetic actions", failures)
            expect(bool(review_with_synth.get("includeSynthetic")), "outbound-action-review should report includeSynthetic when enabled", failures)
        finally:
            conn.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: synthetic_visibility_separation_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
