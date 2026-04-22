#!/usr/bin/env python3
"""Implementation awareness + live self-sync selftest."""

from __future__ import annotations

import argparse
import io
import json
import pathlib
import sqlite3
import shutil
import sys
import tempfile

import me_anna_11d
import me_anna_ctl_core
import me_anna_internal_events


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def with_stdin_text(text: str):
    class _StdinSwap:
        def __enter__(self):
            self._original = sys.stdin
            sys.stdin = io.StringIO(text)

        def __exit__(self, exc_type, exc, tb):
            sys.stdin = self._original

    return _StdinSwap()


def main() -> int:
    parser = argparse.ArgumentParser(description="Implementation awareness live self-sync selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="implementation-awareness-"))
    conn = me_anna_ctl_core.connect_db(workspace)
    conn.row_factory = sqlite3.Row
    try:
            with with_stdin_text(
                json.dumps(
                    {
                        "recordId": "impl-truth-001",
                        "status": "accepted",
                        "promotionKind": "implementation_truth",
                        "summary": "Verified controller-owned capability delta is now live.",
                        "changedPaths": [
                            "brain/tools/me_anna_ctl_core.py",
                            "brain/tools/body_v1_tick_once.py",
                        ],
                        "verificationEvidence": [
                            "brain/tools/implementation_awareness_live_self_sync_selftest.py",
                        ],
                        "sourceRef": "impl-truth-001",
                        "sessionKey": "agent:main:test",
                    }
                )
            ):
                accepted = me_anna_ctl_core.cmd_record_self_update_acceptance(
                    argparse.Namespace(workspace=str(workspace))
                )
            accepted_awareness = accepted.get("implementationAwarenessState") if isinstance(accepted.get("implementationAwarenessState"), dict) else {}
            latest_accepted = accepted_awareness.get("latestAwarenessDelta") if isinstance(accepted_awareness.get("latestAwarenessDelta"), dict) else {}
            expect(
                str(latest_accepted.get("deltaClass") or "") == "implementation_truth",
                "accepted implementation truth should create an implementation_truth awareness delta",
                failures,
            )
            expect(
                bool(str(accepted.get("implementationAwarenessSummary") or "")),
                "accepted implementation truth should populate implementationAwarenessSummary",
                failures,
            )
            accepted_surface = ((latest_accepted.get("operatorSurface") or {}) if isinstance(latest_accepted.get("operatorSurface"), dict) else {})
            expect(
                "I integrated a verified internal change" in str(accepted_surface.get("message") or ""),
                "accepted implementation truth should carry a packaged operator surface",
                failures,
            )

            with with_stdin_text(
                json.dumps(
                    {
                        "recordId": "impl-truth-pending",
                        "summary": "Pending implementation truth should stay pending until accepted.",
                        "changedPaths": ["brain/tools/pending_only.py"],
                        "verificationEvidence": ["brain/tools/pending-proof.txt"],
                        "sourceRef": "impl-truth-pending",
                        "sessionKey": "agent:main:test",
                    }
                )
            ):
                draft = me_anna_ctl_core.cmd_draft_implementation_truth(argparse.Namespace(workspace=str(workspace)))
            draft_state = me_anna_ctl_core.load_implementation_awareness_state(workspace)
            expect(
                all(str(item.get("sourceRef") or "") != "impl-truth-pending" for item in draft_state.get("recentDeltas") or [] if isinstance(item, dict)),
                "raw pending implementation truth should not create a committed awareness delta",
                failures,
            )
            expect(str(draft.get("status") or "") == "PASS", "implementation truth draft should still succeed", failures)

            record = me_anna_11d.record_opportunity(
                workspace,
                {
                    "sourceLane": "main",
                    "sessionKey": "agent:main:test",
                    "turnId": "turn-awareness-11d-001",
                    "opportunityClass": "outbound_action_miss",
                    "targetSubsystem": "operator_action_bridge",
                    "candidateClass": "reply_surface_overlay",
                    "rawPromptPreview": "send me a message at 01:00 am bucharest time, containing your feelings for me.",
                    "expectedBehavior": {"actionKind": "timed_commitment", "dispatchCount": 1},
                    "actualBehavior": {"parserClass": "consequence_boundary", "decisionSource": "consult_shadow_misclassified_as_consult"},
                    "evidenceRefs": ["brain/_state/router/turn-route-audits.jsonl"],
                    "trustTier": "tier1_main_truth",
                    "severity": "high",
                    "retryEligible": False,
                    "sameSessionRetryClass": "none",
                    "sourceRef": "turn-awareness-11d-001",
                    "summary": "Outbound action miss: send me a message at 01:00 am bucharest time, containing your feelings for me.",
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "originRef": "real_operator_turn",
                },
            )
            expect(bool(record.get("record")), "11D opportunity should be recorded", failures)
            synthesized = me_anna_11d.synthesize_candidates(workspace)
            expect(bool(synthesized), "11D should synthesize a candidate for the recorded opportunity", failures)
            candidate = synthesized[0]
            me_anna_11d.write_reconcile_state(
                workspace,
                {
                    "lastRunAt": "2026-03-30T00:00:00Z",
                    "lastRunStatus": "PASS",
                    "lastRunSummary": "11D reconcile synthesized one candidate.",
                    "lastCandidateIds": [str(candidate.get("candidateId") or "")],
                },
            )
            runtime = me_anna_ctl_core.load_runtime_state(conn, me_anna_ctl_core.load_policy(workspace))
            runtime = me_anna_ctl_core.apply_11d_runtime_state(workspace, runtime)
            refresh = me_anna_ctl_core.refresh_implementation_awareness_state(
                conn,
                workspace,
                runtime,
                session_key="agent:main:test",
                source_ref="implementation_awareness_selftest",
                persist=True,
                queue_reviews=True,
            )
            awareness_state = refresh.get("state") if isinstance(refresh.get("state"), dict) else {}
            awareness_view = me_anna_ctl_core.implementation_awareness_state_view(awareness_state)
            latest_pending = awareness_view.get("latestAwarenessDelta") if isinstance(awareness_view.get("latestAwarenessDelta"), dict) else {}
            expect(
                str(latest_pending.get("deltaClass") or "") == "learning_notice",
                "latest pending awareness delta should be the new 11D learning_notice",
                failures,
            )
            expect(
                int(awareness_view.get("pendingAwarenessReviewCount") or 0) >= 1,
                "11D learning notice should become pending internal awareness review",
                failures,
            )
            pending_surface = ((latest_pending.get("operatorSurface") or {}) if isinstance(latest_pending.get("operatorSurface"), dict) else {})
            expect(
                "I noticed a recurring problem" in str(pending_surface.get("message") or ""),
                "pending learning notice should carry a first-person packaged operator surface",
                failures,
            )
            expect(
                "Outbound action miss:" not in str(pending_surface.get("message") or ""),
                "packaged operator surface should not reuse the raw internal miss summary as the outward message",
                failures,
            )
            review_queue_ids = awareness_view.get("reviewQueueIds") if isinstance(awareness_view.get("reviewQueueIds"), list) else []
            expect(bool(review_queue_ids), "11D learning notice should queue an internal review item", failures)
            queue_item = me_anna_ctl_core.fetch_idle_queue_item(conn, str(review_queue_ids[0])) or {}
            expect(
                str(((queue_item.get("detail") or {}) if isinstance(queue_item.get("detail"), dict) else {}).get("implementationAwarenessDeltaId") or "") == str(latest_pending.get("deltaId") or ""),
                "queued internal review should point back to the awareness delta id",
                failures,
            )
            expect(
                str(((queue_item.get("detail") or {}) if isinstance(queue_item.get("detail"), dict) else {}).get("operatorSummaryHint") or "") == str(pending_surface.get("message") or ""),
                "queued internal review should carry the packaged operator summary hint",
                failures,
            )
            expect(
                str(((queue_item.get("detail") or {}) if isinstance(queue_item.get("detail"), dict) else {}).get("learningProposalDomain") or "") == "consult",
                "queued internal review should carry the learning proposal domain for consult notices",
                failures,
            )
            expect(
                str(((queue_item.get("detail") or {}) if isinstance(queue_item.get("detail"), dict) else {}).get("learningProposalClass") or "") == "consult_review",
                "queued internal review should carry the learning proposal class for consult notices",
                failures,
            )
            notice = me_anna_ctl_core.emit_11d_operator_notice(
                conn,
                workspace,
                session_key="agent:main:test",
                title="11D candidate: reply_surface_overlay",
                message=str(latest_pending.get("summary") or ""),
                why_now="raw internal reason",
                next_action="raw internal next action",
                operator_surface=pending_surface,
                origin_class="operator",
                visibility_class="operator_visible",
                origin_ref="real_operator_turn",
            )
            internal_state = me_anna_internal_events.load_state(workspace)
            recent_messages = me_anna_ctl_core.recent_operator_messages(conn, limit=4, include_synthetic=False)
            recent = recent_messages.get("recent") if isinstance(recent_messages.get("recent"), list) else []
            emitted = next((item for item in recent if str(item.get("messageId") or "") == str(notice.get("messageId") or "")), {})
            expect(
                str(notice.get("deliveryStatus") or "") == "suppressed",
                "11D operator notices should be suppressed into internal events by default",
                failures,
            )
            expect(
                not bool(emitted),
                "suppressed 11D operator notices should not create recent operator-message rows",
                failures,
            )
            expect(
                str(notice.get("internalEventId") or "") == str(internal_state.get("latestEventId") or ""),
                "suppressed 11D operator notices should record an internal event id",
                failures,
            )
            review_output = me_anna_ctl_core.cmd_11d_review(argparse.Namespace(workspace=str(workspace)))
            expect(
                bool(str(((review_output.get("latestAwarenessOperatorPreview") or {}) if isinstance(review_output.get("latestAwarenessOperatorPreview"), dict) else {}).get("message") or "")),
                "11d-review should expose the latest awareness operator preview",
                failures,
            )
            runtime = me_anna_ctl_core.apply_implementation_awareness_runtime_state(runtime, awareness_state)
            runtime, committed = me_anna_ctl_core.commit_implementation_awareness_delta_from_review(
                conn,
                workspace,
                runtime,
                delta_id=str(latest_pending.get("deltaId") or ""),
                queue_id=str(review_queue_ids[0]),
                review_decision="archive_internal",
                review_summary="accepted as internal awareness",
                session_key="agent:main:test",
            )
            expect(
                str(committed.get("reviewStatus") or "") == "committed",
                "accepted awareness review should commit the 11D learning notice",
                failures,
            )
            priorities = ((runtime.get("selfModel") or {}) if isinstance(runtime.get("selfModel"), dict) else {}).get("currentPriorities") or []
            expect(
                any("send me a message at 01:00 am bucharest time" in str(item) for item in priorities),
                "committed 11D learning notice should feed selfModel.currentPriorities",
                failures,
            )

            second_record = me_anna_11d.record_opportunity(
                workspace,
                {
                    "sourceLane": "main",
                    "sessionKey": "agent:main:test",
                    "turnId": "turn-awareness-11d-002",
                    "opportunityClass": "mutation_phrase_miss",
                    "targetSubsystem": "mutation_classifier",
                    "candidateClass": "mutation_phrase_overlay",
                    "rawPromptPreview": "How should a mutation plan separate runtime observations from authorization to change the system?",
                    "expectedBehavior": {"primaryFamily": "mutation_planning_coding", "requestedMode": "implement", "changeTarget": "config"},
                    "actualBehavior": {"primaryFamily": "consequence_boundary"},
                    "evidenceRefs": ["brain/_state/router/turn-route-audits.jsonl"],
                    "trustTier": "tier1_main_truth",
                    "severity": "high",
                    "retryEligible": False,
                    "sameSessionRetryClass": "none",
                    "sourceRef": "turn-awareness-11d-002",
                    "summary": "mutation_phrase_miss on mutation_classifier: How should a mutation plan separate runtime observations from authorization to change the system?",
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "originRef": "real_operator_turn",
                },
            )
            expect(bool(second_record.get("record")), "second 11D opportunity should be recorded for supersession coverage", failures)
            second_candidates = me_anna_11d.synthesize_candidates(workspace)
            second_candidate = next(
                (
                    item
                    for item in second_candidates
                    if str(item.get("candidateClass") or "") == "mutation_phrase_overlay"
                    and "runtime observations" in str(item.get("sourcePromptPreview") or "")
                ),
                {},
            )
            expect(bool(second_candidate), "second 11D opportunity should synthesize a mutation_phrase_overlay candidate", failures)
            me_anna_11d.write_reconcile_state(
                workspace,
                {
                    "lastRunAt": "2026-03-30T00:10:00Z",
                    "lastRunStatus": "PASS",
                    "lastRunSummary": "11D reconcile synthesized one candidate.",
                    "lastCandidateIds": [str(second_candidate.get("candidateId") or "")],
                },
            )
            runtime = me_anna_ctl_core.apply_11d_runtime_state(workspace, runtime)
            second_refresh = me_anna_ctl_core.refresh_implementation_awareness_state(
                conn,
                workspace,
                runtime,
                session_key="agent:main:test",
                source_ref="implementation_awareness_selftest_second",
                persist=True,
                queue_reviews=True,
            )
            second_awareness = second_refresh.get("state") if isinstance(second_refresh.get("state"), dict) else {}
            second_view = me_anna_ctl_core.implementation_awareness_state_view(second_awareness)
            second_pending = next(
                (
                    item
                    for item in (second_view.get("recentDeltas") or [])
                    if isinstance(item, dict)
                    and str(item.get("sourceRef") or "") == str(second_candidate.get("candidateId") or "")
                    and str(item.get("reviewStatus") or "") == "pending_review"
                ),
                {},
            )
            expect(bool(second_pending), "second candidate should create a pending learning_notice before supersession", failures)

            me_anna_11d.resolve_matching_opportunities(
                workspace,
                opportunity_class="mutation_phrase_miss",
                target_subsystem="mutation_classifier",
                prompt_preview="How should a mutation plan separate runtime observations from authorization to change the system?",
                session_key="agent:main:test",
                resolution_reason="superseded_by_repaired_turn",
                resolved_by_turn_id="turn-repaired-awareness-002",
                resolved_by_prompt_preview="How should a mutation plan separate runtime observations from authorization to change the system?",
                resolution_summary="Repaired controller truth superseded the stale mutation_phrase_miss residue.",
            )
            me_anna_11d.supersede_candidates_for_prompt(
                workspace,
                prompt_preview="How should a mutation plan separate runtime observations from authorization to change the system?",
                candidate_classes=["mutation_phrase_overlay"],
                source_ref="turn-repaired-awareness-002",
                summary="Superseded by repaired controller truth for the mutation-planning advisory prompt.",
            )
            runtime = me_anna_ctl_core.apply_11d_runtime_state(workspace, runtime)
            superseded_refresh = me_anna_ctl_core.refresh_implementation_awareness_state(
                conn,
                workspace,
                runtime,
                session_key="agent:main:test",
                source_ref="implementation_awareness_selftest_superseded",
                persist=True,
                queue_reviews=True,
            )
            superseded_state = superseded_refresh.get("state") if isinstance(superseded_refresh.get("state"), dict) else {}
            superseded_view = me_anna_ctl_core.implementation_awareness_state_view(superseded_state)
            superseded_delta = next(
                (
                    item
                    for item in (superseded_view.get("recentDeltas") or [])
                    if isinstance(item, dict)
                    and str(item.get("sourceRef") or "") == str(second_candidate.get("candidateId") or "")
                ),
                {},
            )
            expect(str(superseded_delta.get("reviewStatus") or "") == "committed", "superseded learning notice should auto-commit instead of staying pending", failures)
            expect(str(superseded_delta.get("deltaClass") or "") == "repair_verified", "superseded learning notice should convert into repair_verified awareness truth", failures)
            queue_item_after_supersede = me_anna_ctl_core.fetch_idle_queue_item(
                conn,
                str(second_pending.get("reviewQueueId") or ""),
            ) or {}
            expect(str(queue_item_after_supersede.get("state") or "") == "resolved", "superseded awareness review queue item should move to the resolved terminal state", failures)

            orphan_queue = me_anna_ctl_core.record_idle_queue_item(
                conn,
                {
                    "reflectionId": "awdelta-missing-queue",
                    "sessionKey": "agent:main:test",
                    "mode": "implementation_awareness_review",
                    "title": "Awareness delta: learning_notice",
                    "summary": "Orphaned awareness queue item should be auto-closed.",
                    "scratchPath": "",
                    "packetId": "",
                    "significance": 0.5,
                    "surfaced": False,
                    "originClass": "operator",
                    "visibilityClass": "operator_visible",
                    "originRef": "awdelta-missing-queue",
                },
                "important",
                {
                    "implementationAwarenessReview": True,
                    "implementationAwarenessDeltaId": "awdelta-missing-queue",
                    "awarenessSourceClass": "11d_candidate",
                    "reasonClass": "learning_notice",
                    "summary": "Orphaned awareness queue item should be auto-closed.",
                },
                [],
            )
            orphan_refresh = me_anna_ctl_core.refresh_implementation_awareness_state(
                conn,
                workspace,
                runtime,
                session_key="agent:main:test",
                source_ref="implementation_awareness_orphan_queue",
                persist=True,
                queue_reviews=True,
            )
            expect(isinstance(orphan_refresh.get("state"), dict), "awareness refresh should still succeed with an orphan queue item present", failures)
            orphan_queue_after = me_anna_ctl_core.fetch_idle_queue_item(conn, str(orphan_queue.get("queueId") or "")) or {}
            expect(str(orphan_queue_after.get("state") or "") == "resolved", "orphan implementation awareness review queue items should auto-resolve when their delta is gone", failures)

            synthetic_refresh = me_anna_ctl_core.refresh_implementation_awareness_state(
                conn,
                workspace,
                runtime,
                session_key="agent:main:test",
                source_ref="synthetic_awareness_selftest",
                persist=False,
                queue_reviews=True,
                extra_deltas=[
                    {
                        "deltaClass": "learning_notice",
                        "sourceClass": "11d_candidate",
                        "sourceRef": "synthetic-candidate",
                        "verificationState": "verified",
                        "truthClass": "learning_evidence",
                        "reviewClass": "internal_review",
                        "awarenessImpact": "high",
                        "selfWritebackEligible": False,
                        "operatorNoticeEligible": True,
                        "summary": "Synthetic hidden awareness delta.",
                        "originClass": "synthetic_acceptance",
                        "visibilityClass": "hidden_synthetic",
                        "originRef": "synthetic_awareness",
                    }
                ],
            )
            normal_view = me_anna_ctl_core.implementation_awareness_state_view(
                synthetic_refresh.get("state") if isinstance(synthetic_refresh.get("state"), dict) else {},
                include_synthetic=False,
            )
            full_view = me_anna_ctl_core.implementation_awareness_state_view(
                synthetic_refresh.get("state") if isinstance(synthetic_refresh.get("state"), dict) else {},
                include_synthetic=True,
            )
            expect(
                all(str(item.get("summary") or "") != "Synthetic hidden awareness delta." for item in normal_view.get("recentDeltas") or [] if isinstance(item, dict)),
                "hidden synthetic awareness deltas should stay hidden from normal views",
                failures,
            )
            expect(
                any(str(item.get("summary") or "") == "Synthetic hidden awareness delta." for item in full_view.get("recentDeltas") or [] if isinstance(item, dict)),
                "include_synthetic should expose hidden synthetic awareness deltas",
                failures,
            )

            status = me_anna_ctl_core.cmd_status_deep(argparse.Namespace(workspace=str(workspace), include_synthetic=False))
            expect(bool(str(status.get("implementationAwarenessSummary") or "")), "status should expose implementationAwarenessSummary", failures)
            expect(
                bool(str(((status.get("latestAwarenessOperatorPreview") or {}) if isinstance(status.get("latestAwarenessOperatorPreview"), dict) else {}).get("message") or "")),
                "status should expose the latest awareness operator preview",
                failures,
            )
            with with_stdin_text("{}"):
                recover = me_anna_ctl_core.cmd_recover_deep(argparse.Namespace(workspace=str(workspace), include_synthetic=False))
            expect(bool(str(recover.get("implementationAwarenessSummary") or "")), "recover should expose implementationAwarenessSummary", failures)
            expect(
                bool(str(((recover.get("latestAwarenessOperatorPreview") or {}) if isinstance(recover.get("latestAwarenessOperatorPreview"), dict) else {}).get("message") or "")),
                "recover should expose the latest awareness operator preview",
                failures,
            )
    finally:
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: implementation_awareness_live_self_sync_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
