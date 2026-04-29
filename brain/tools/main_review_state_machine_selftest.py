#!/usr/bin/env python3
"""Deterministic selftest for canonical queue ownership and main-review authority."""

from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import me_anna_ctl as ctl
import codex_main_review as codex_review


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def make_workspace(prefix: str) -> tuple[Path, Path]:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return root, workspace


def queue_detail(initiative_class: str, **overrides: Any) -> dict[str, Any]:
    base = {
        "initiativeClass": initiative_class,
        "reasonClass": "approval_boundary_pending" if initiative_class == "approval_request" else "long_silence_window",
        "questionKey": "",
        "replyRequired": True,
        "followupLevel": 0,
        "riskClass": "medium",
        "shouldPause": False,
        "title": "Approval request: grounded-sensor-upgrade" if initiative_class == "approval_request" else "Check-in: long silence window reached",
        "summary": "A bounded operator reciprocity action is due.",
        "proposalKey": "",
        "approvalBoundary": "",
        "approvalStopAt": "",
        "sourceGapId": "",
    }
    base.update(overrides)
    return base


def write_gap_queue(workspace: Path) -> None:
    ctl.write_capability_gap_queue_state(
        workspace,
        {
            "entries": [
                {
                    "gapId": "grounded-sensor-upgrade",
                    "title": "Grounded sensor upgrade",
                    "whyItMatters": "A bounded sensing improvement needs explicit approval before any activation.",
                    "approvalBoundary": "research_only_requires_explicit_sensor_activation_approval",
                    "approvalStopAt": "Stop before any actual sensor activation or runtime change.",
                    "selectionState": "primary",
                    "currentState": "noticed",
                    "autonomyClass": "explicit_approval_required",
                    "changeClass": "bounded_sensing_improvement",
                    "provingPriority": 1.0,
                    "provingTargetSensorClass": "external_consequence_state",
                    "provingTargetSubgap": "approval_boundary_pending",
                }
            ]
        },
    )


def seed_runtime(
    conn: sqlite3.Connection,
    *,
    queued_approval: dict[str, Any] | None = None,
    queued_checkin: dict[str, Any] | None = None,
) -> None:
    runtime = ctl.ensure_runtime_defaults({})
    operator_reciprocity = runtime.get("operatorReciprocity") if isinstance(runtime.get("operatorReciprocity"), dict) else {}
    if queued_approval:
        operator_reciprocity["queuedApprovalCandidate"] = queued_approval
    if queued_checkin:
        operator_reciprocity["queuedCheckinCandidate"] = queued_checkin
    runtime["operatorReciprocity"] = operator_reciprocity
    ctl.save_runtime_state(conn, runtime)


def message_count(conn: sqlite3.Connection, queue_id: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS count_value FROM operator_messages WHERE queue_id = ? AND status != 'suppressed';",
        (queue_id,),
    ).fetchone()
    return int((row or {})["count_value"] or 0) if row else 0


def latest_message_id(conn: sqlite3.Connection, queue_id: str) -> str:
    row = conn.execute(
        """
        SELECT message_id
        FROM operator_messages
        WHERE queue_id = ? AND status != 'suppressed'
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (queue_id,),
    ).fetchone()
    return str(row["message_id"]) if row else ""


def insert_authoritative_main_review(
    conn: sqlite3.Connection,
    queue_item: dict[str, Any],
    *,
    decision: str,
    status: str = "pass",
    reasoning_effort: str = "",
) -> str:
    review_id = str(uuid.uuid4())
    created_at = ctl.now_iso()
    requirement_class = ctl.main_review_requirement_class(queue_item)
    resolved_reasoning_effort = ctl.normalize_reasoning_effort(reasoning_effort) or ctl.required_reasoning_effort_for_requirement_class(requirement_class)
    conn.execute(
        """
        INSERT INTO idle_main_reviews(
            review_id, queue_id, reflection_id, session_key, status, decision, operator_summary, why_now,
            bounded_next_action, stop_boundary, memory_impact, commitment_handling, coherence_impact,
            review_requirement_class, contract_satisfied, contract_version, policy_fingerprint, reasoning_effort,
            raw_text, evidence_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            review_id,
            ctl.coerce_text(queue_item.get("queueId")),
            ctl.coerce_text(queue_item.get("reflectionId")),
            ctl.coerce_text(queue_item.get("sessionKey")) or "__idle__",
            status,
            decision,
            "I need your approval for the bounded sensing move." if requirement_class else "A bounded internal action should proceed.",
            "This matters now because the canonical queue owner is already active.",
            "Promote only this reviewed action.",
            "Stop before any actual sensor activation or send.",
            "none",
            "none",
            "reviewed_action",
            requirement_class,
            1,
            ctl.MAIN_REVIEW_CONTRACT_VERSION,
            ctl.current_main_review_policy_fingerprint(),
            resolved_reasoning_effort,
            f"decision: {decision}",
            "[]",
            created_at,
        ),
    )
    conn.commit()
    return review_id


def insert_duplicate_checkin_rows(workspace: Path) -> None:
    db_path = workspace / ctl.DB_REL
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    now_old = "2026-03-13T00:00:00Z"
    now_new = "2026-03-13T01:00:00Z"
    for statement in ctl.SCHEMA_SQL:
        conn.execute(statement)
    detail_json = json.dumps(
        queue_detail(
            "checkin",
            questionKey="operator-long-silence-checkin",
            reasonClass="long_silence_window",
            title="Check-in: long silence window reached",
            summary="The operator has been quiet for long enough that a check-in should be reviewed.",
        ),
        ensure_ascii=True,
    )
    for queue_id, reflection_id, created_at in [
        ("checkin-old", "refl-old", now_old),
        ("checkin-new", "refl-new", now_new),
    ]:
        conn.execute(
            """
            INSERT INTO idle_deliberation_queue(
                queue_id, reflection_id, session_key, mode, title, summary, scratch_path, packet_id, significance,
                surfaced, state, severity_hint, backvoice_review_id, main_review_id, operator_message_id,
                failover_after, bypassed_main, detail_json, evidence_json, created_at, updated_at
            )
            VALUES (?, ?, 'me-anna-checkin', 'operator_reciprocity', 'Check-in: long silence window reached',
                    'The operator has been quiet for long enough that a check-in should be reviewed.', '', '', 0.58,
                    0, 'pending_backvoice', 'important', '', '', '', '', 0, ?, '[]', ?, ?);
            """,
            (queue_id, reflection_id, detail_json, created_at, created_at),
        )
    conn.commit()
    conn.close()


@contextmanager
def patched_deliberation(
    *,
    decision: str,
    contract_satisfied: bool,
    review_contract_state: str,
    review_authority_state: str,
    reasoning_effort: str = "",
) -> Iterator[None]:
    original_consult = ctl.maybe_consult_backvoice
    original_run_main = ctl.run_main_idle_review

    def fake_consult(*args: Any, **kwargs: Any) -> dict[str, Any]:
        return {
            "provider": "codex",
            "winner": "codex",
            "shadow": False,
            "promotionState": "codex_primary",
            "results": {
                "codex": {
                    "status": "pass",
                    "decision": "accept",
                    "summary": "Backvoice accepts the queued item for main review.",
                    "nextAction": "Proceed to main review.",
                    "risks": [],
                    "evidencePaths": [],
                    "provider": "codex",
                }
            },
        }

    def fake_main(
        workspace: Path,
        queue_item: dict[str, Any],
        backvoice_review: dict[str, Any],
        self_model: dict[str, Any],
        commitments: list[dict[str, Any]],
        contradictions: list[dict[str, Any]],
        recovery: dict[str, Any] | None,
        memories: list[dict[str, Any]],
        policy: dict[str, Any],
        continuity_block: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        requirement_class = ctl.main_review_requirement_class(queue_item)
        resolved_reasoning_effort = ctl.normalize_reasoning_effort(reasoning_effort) or ctl.required_reasoning_effort_for_requirement_class(requirement_class)
        return {
            "status": "pass" if contract_satisfied else "warn",
            "decision": decision,
            "operatorSummary": "I need your approval for this bounded action." if requirement_class else "Promote this internal action.",
            "whyNow": "This matters now because the canonical queue owner is already live.",
            "boundedNextAction": "Advance only this reviewed item.",
            "stopBoundary": "Stop before any actual sensor activation or send." if requirement_class else "",
            "memoryImpact": "none",
            "commitmentHandling": "none",
            "coherenceImpact": "reviewed_action",
            "reviewRequirementClass": requirement_class,
            "reviewContractState": review_contract_state,
            "contractSatisfied": contract_satisfied,
            "reviewContractVersion": ctl.MAIN_REVIEW_CONTRACT_VERSION,
            "policyFingerprint": ctl.current_main_review_policy_fingerprint(),
            "reviewAuthorityState": review_authority_state,
            "reasoningEffort": resolved_reasoning_effort,
            "requiredReasoningEffort": ctl.required_reasoning_effort_for_requirement_class(requirement_class),
            "reviewReasoningState": "satisfied" if ctl.reasoning_effort_meets_required(requirement_class, resolved_reasoning_effort) else "pending_xhigh_rerun",
            "rawText": f"decision: {decision}",
            "evidencePaths": [],
            "durationMs": 1,
            "sessionId": f"selftest-{ctl.coerce_text(queue_item.get('queueId'))[:8]}",
        }

    ctl.maybe_consult_backvoice = fake_consult
    ctl.run_main_idle_review = fake_main
    try:
        yield
    finally:
        ctl.maybe_consult_backvoice = original_consult
        ctl.run_main_idle_review = original_run_main


def run_drain(workspace: Path) -> dict[str, Any]:
    return ctl.idle_deliberation_drain_internal(argparse.Namespace(workspace=str(workspace)), {"maxItems": 1})


def status_recover_projection(
    workspace: Path,
    conn: sqlite3.Connection,
    *,
    queued_approval: dict[str, Any] | None = None,
    queued_checkin: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    seed_runtime(conn, queued_approval=queued_approval, queued_checkin=queued_checkin)
    return (
        ctl.cmd_status_deep(argparse.Namespace(workspace=str(workspace))),
        ctl.cmd_recover_deep(argparse.Namespace(workspace=str(workspace))),
    )


def approval_positive_case() -> TestResult:
    _, workspace = make_workspace("main-review-owner-approval-positive-")
    conn = ctl.connect_db(workspace)
    write_gap_queue(workspace)
    detail = queue_detail(
        "approval_request",
        proposalKey="approval-request-grounded-sensor-upgrade",
        reasonClass="approval_boundary_pending",
        title="Approval request: grounded-sensor-upgrade",
        summary="Grounded sensor upgrade now needs explicit approval.",
        approvalBoundary="research_only_requires_explicit_sensor_activation_approval",
        approvalStopAt="Stop before any actual sensor activation.",
        sourceGapId="grounded-sensor-upgrade",
    )
    queued = ctl.queue_operator_reciprocity_item(conn, "me-anna-selftest", detail, [])
    queue_id = ctl.coerce_text(queued.get("queueId"))
    with patched_deliberation(
        decision="promote_important",
        contract_satisfied=True,
        review_contract_state="satisfied",
        review_authority_state="authoritative",
    ):
        run_drain(workspace)
    queue_item = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    latest_review = ctl.latest_main_review_for_queue(conn, queue_id) or {}
    owner = ctl.find_live_queue_owner_by_subject_key(conn, "approval_request:approval-request-grounded-sensor-upgrade") or {}
    candidate = ctl.canonicalize_queued_approval_candidate(
        conn,
        {
            "proposalKey": "approval-request-grounded-sensor-upgrade",
            "initiativeClass": "approval_request",
            "dueNow": True,
        },
    )
    status_payload, recover_payload = status_recover_projection(workspace, conn, queued_approval=candidate)
    status_candidate = ctl.normalize_operator_reciprocity_wait(
        ((status_payload.get("operatorReciprocity") or {}) if isinstance(status_payload.get("operatorReciprocity"), dict) else {}).get("queuedApprovalCandidate")
    )
    recover_candidate = ctl.normalize_operator_reciprocity_wait(
        ((recover_payload.get("operatorReciprocity") or {}) if isinstance(recover_payload.get("operatorReciprocity"), dict) else {}).get("queuedApprovalCandidate")
    )
    ok = (
        ctl.coerce_text(queue_item.get("state")) == "message_queued"
        and message_count(conn, queue_id) == 1
        and ctl.coerce_text(latest_review.get("reviewAuthorityState")) == "authoritative"
        and ctl.coerce_text(owner.get("queueId")) == queue_id
        and ctl.coerce_text(candidate.get("deliveryState")) == "queued_operator_message"
        and ctl.coerce_text(status_candidate.get("deliveryQueueId")) == queue_id
        and ctl.coerce_text(recover_candidate.get("deliveryQueueId")) == queue_id
    )
    return TestResult(
        "approval_positive_path",
        ok,
        f"state={queue_item.get('state')} messages={message_count(conn, queue_id)} owner={owner.get('queueId')} statusQueue={status_candidate.get('deliveryQueueId')} recoverQueue={recover_candidate.get('deliveryQueueId')}",
    )


def approval_hold_case() -> TestResult:
    _, workspace = make_workspace("main-review-owner-approval-hold-")
    conn = ctl.connect_db(workspace)
    detail = queue_detail(
        "approval_request",
        proposalKey="approval-request-grounded-sensor-upgrade",
        reasonClass="approval_boundary_pending",
        title="Approval request: grounded-sensor-upgrade",
        summary="Grounded sensor upgrade now needs explicit approval.",
        approvalBoundary="research_only_requires_explicit_sensor_activation_approval",
        approvalStopAt="Stop before any actual sensor activation.",
        sourceGapId="grounded-sensor-upgrade",
    )
    queued = ctl.queue_operator_reciprocity_item(conn, "me-anna-selftest", detail, [])
    queue_id = ctl.coerce_text(queued.get("queueId"))
    with patched_deliberation(
        decision="hold",
        contract_satisfied=True,
        review_contract_state="satisfied",
        review_authority_state="authoritative",
    ):
        run_drain(workspace)
    queue_item = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    latest_review = ctl.latest_main_review_for_queue(conn, queue_id) or {}
    owner = ctl.find_live_queue_owner_by_subject_key(conn, "approval_request:approval-request-grounded-sensor-upgrade") or {}
    ok = (
        ctl.coerce_text(queue_item.get("state")) == "hold"
        and message_count(conn, queue_id) == 0
        and ctl.coerce_text(latest_review.get("decision")) == "hold"
        and ctl.coerce_text(latest_review.get("reviewAuthorityState")) == "authoritative"
        and ctl.coerce_text(owner.get("queueId")) == queue_id
    )
    return TestResult(
        "approval_hold_path",
        ok,
        f"state={queue_item.get('state')} messages={message_count(conn, queue_id)} owner={owner.get('queueId')} decision={latest_review.get('decision')}",
    )


def checkin_reconcile_and_ready_case() -> TestResult:
    _, workspace = make_workspace("main-review-owner-checkin-")
    insert_duplicate_checkin_rows(workspace)
    conn = ctl.connect_db(workspace)
    live_rows = ctl.live_queue_items_for_subject_key(conn, "checkin:operator-long-silence-checkin:0")
    archived_rows = conn.execute(
        """
        SELECT COUNT(*) AS count_value
        FROM idle_deliberation_queue
        WHERE canonical_subject_key = 'checkin:operator-long-silence-checkin:0'
          AND state = 'archived';
        """
    ).fetchone()
    winner = ctl.find_live_queue_owner_by_subject_key(conn, "checkin:operator-long-silence-checkin:0") or {}
    blocked_candidate = ctl.canonicalize_long_silence_checkin_candidate(
        conn,
        {
            "questionKey": "operator-long-silence-checkin",
            "initiativeClass": "checkin",
            "replyRequired": True,
            "followupLevel": 0,
            "dueNow": True,
            "deliveryState": "queued_only",
        },
    )
    review_id = insert_authoritative_main_review(conn, winner, decision="promote_important")
    message_meta = ctl.create_operator_message(
        conn,
        workspace,
        winner,
        "important",
        ctl.coerce_text(winner.get("title")) or "Check-in",
        "I want to check in after the long silence.",
        "The canonical long-silence queue owner is live.",
        "Prepare one unsent check-in draft.",
        "telegram",
        "",
        review_id,
        [],
    )
    ctl.update_idle_queue_item(
        conn,
        ctl.coerce_text(winner.get("queueId")),
        state="message_queued",
        mainReviewId=review_id,
        operatorMessageId=ctl.coerce_text(message_meta.get("messageId")),
    )
    ready_candidate = ctl.canonicalize_long_silence_checkin_candidate(
        conn,
        {
            "questionKey": "operator-long-silence-checkin",
            "initiativeClass": "checkin",
            "replyRequired": True,
            "followupLevel": 0,
            "dueNow": True,
            "deliveryState": "queued_only",
        },
    )
    ok = (
        len(live_rows) == 1
        and int((archived_rows or {})["count_value"] or 0) == 1
        and ctl.coerce_text(blocked_candidate.get("deliveryState")) == "queued_for_review"
        and ctl.coerce_text(blocked_candidate.get("reviewContractState")) == "pending_review"
        and ctl.coerce_text(ready_candidate.get("deliveryState")) == "queued_operator_message"
        and ctl.coerce_text(ready_candidate.get("deliveryQueueId")) == ctl.coerce_text(winner.get("queueId"))
        and message_count(conn, ctl.coerce_text(winner.get("queueId"))) == 1
    )
    return TestResult(
        "checkin_reconcile_then_ready",
        ok,
        f"live={len(live_rows)} archived={int((archived_rows or {})['count_value'] or 0)} blocked={blocked_candidate.get('deliveryState')} ready={ready_candidate.get('deliveryState')}",
    )


def dream_positive_case() -> TestResult:
    _, workspace = make_workspace("main-review-owner-dream-")
    conn = ctl.connect_db(workspace)
    reflection = ctl.record_idle_reflection(
        conn,
        "me-anna-selftest",
        "dream",
        "codex",
        "pass",
        "Dream: grounded sensing matters",
        "A meaningful internal dream item should be reviewed.",
        "",
        0.81,
        False,
        "",
        "",
        [],
        {"suggestedNextAction": "Review the dream output."},
        [],
    )
    queued = ctl.record_idle_queue_item(
        conn,
        {
            **reflection,
            "sessionKey": "me-anna-selftest",
            "mode": "dream",
            "title": "Dream: grounded sensing matters",
            "summary": "A meaningful internal dream item should be reviewed.",
            "scratchPath": "",
            "packetId": "",
            "significance": 0.81,
            "surfaced": False,
        },
        "important",
        {"suggestedNextAction": "Review the dream output."},
        [],
    )
    queue_id = ctl.coerce_text(queued.get("queueId"))
    with patched_deliberation(
        decision="promote_important",
        contract_satisfied=True,
        review_contract_state="satisfied",
        review_authority_state="authoritative",
    ):
        run_drain(workspace)
    queue_item = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    latest_review = ctl.latest_main_review_for_queue(conn, queue_id) or {}
    owner = ctl.find_live_queue_owner_by_subject_key(conn, ctl.coerce_text(queue_item.get("canonicalSubjectKey"))) or {}
    ok = (
        ctl.coerce_text(queue_item.get("state")) == "message_queued"
        and ctl.main_review_use_codex_primary(queue_item)
        and ctl.coerce_text(latest_review.get("reviewAuthorityState")) == "authoritative"
        and ctl.coerce_text(owner.get("queueId")) == queue_id
        and message_count(conn, queue_id) == 1
    )
    return TestResult(
        "dream_positive_path",
        ok,
        f"state={queue_item.get('state')} codexPrimary={ctl.main_review_use_codex_primary(queue_item)} owner={owner.get('queueId')} messages={message_count(conn, queue_id)}",
    )


def invalid_contract_case() -> TestResult:
    _, workspace = make_workspace("main-review-owner-invalid-")
    conn = ctl.connect_db(workspace)
    detail = queue_detail(
        "approval_request",
        proposalKey="approval-request-grounded-sensor-upgrade",
        reasonClass="approval_boundary_pending",
        title="Approval request: grounded-sensor-upgrade",
        summary="Grounded sensor upgrade now needs explicit approval.",
        approvalBoundary="research_only_requires_explicit_sensor_activation_approval",
        approvalStopAt="Stop before any actual sensor activation.",
        sourceGapId="grounded-sensor-upgrade",
    )
    queued = ctl.queue_operator_reciprocity_item(conn, "me-anna-selftest", detail, [])
    queue_id = ctl.coerce_text(queued.get("queueId"))
    with patched_deliberation(
        decision="promote_important",
        contract_satisfied=False,
        review_contract_state="missing_required_fields",
        review_authority_state="non_authoritative",
    ):
        run_drain(workspace)
    queue_item = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    latest_review = ctl.latest_main_review_for_queue(conn, queue_id) or {}
    owner = ctl.find_live_queue_owner_by_subject_key(conn, "approval_request:approval-request-grounded-sensor-upgrade") or {}
    ok = (
        ctl.coerce_text(queue_item.get("state")) == "pending_main"
        and message_count(conn, queue_id) == 0
        and ctl.coerce_text(latest_review.get("reviewContractState")) == "unsatisfied"
        and ctl.coerce_text(latest_review.get("reviewAuthorityState")) == "non_authoritative"
        and ctl.coerce_text(owner.get("queueId")) == queue_id
    )
    return TestResult(
        "invalid_contract_no_effect",
        ok,
        f"state={queue_item.get('state')} messages={message_count(conn, queue_id)} contract={latest_review.get('reviewContractState')} authority={latest_review.get('reviewAuthorityState')}",
    )


def meaningful_pending_xhigh_rerun_case() -> TestResult:
    _, workspace = make_workspace("main-review-owner-xhigh-rerun-")
    conn = ctl.connect_db(workspace)
    reflection = ctl.record_idle_reflection(
        conn,
        "me-anna-selftest",
        "dream",
        "codex",
        "pass",
        "Dream: grounded sensing still matters",
        "A meaningful internal dream item should be reviewed at xhigh.",
        "",
        0.84,
        False,
        "",
        "",
        [],
        {"suggestedNextAction": "Review the dream output."},
        [],
    )
    queued = ctl.record_idle_queue_item(
        conn,
        {
            **reflection,
            "sessionKey": "me-anna-selftest",
            "mode": "dream",
            "title": "Dream: grounded sensing still matters",
            "summary": "A meaningful internal dream item should be reviewed at xhigh.",
            "scratchPath": "",
            "packetId": "",
            "significance": 0.84,
            "surfaced": False,
        },
        "important",
        {"suggestedNextAction": "Review the dream output."},
        [],
    )
    queue_id = ctl.coerce_text(queued.get("queueId"))
    with patched_deliberation(
        decision="promote_important",
        contract_satisfied=True,
        review_contract_state="satisfied",
        review_authority_state="non_authoritative",
        reasoning_effort="high",
    ):
        run_drain(workspace)
    queue_item = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    first_review = ctl.latest_main_review_for_queue(conn, queue_id) or {}
    first_surface = ctl.active_queue_review_surface(conn, queue_item)
    ctl.reconcile_pending_main_reasoning_floor(conn)
    queue_item_after_reconcile = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    reconcile_surface = ctl.active_queue_review_surface(conn, queue_item_after_reconcile)
    with patched_deliberation(
        decision="promote_important",
        contract_satisfied=True,
        review_contract_state="satisfied",
        review_authority_state="authoritative",
        reasoning_effort="xhigh",
    ):
        run_drain(workspace)
    final_queue = ctl.fetch_idle_queue_item(conn, queue_id) or {}
    final_review = ctl.latest_main_review_for_queue(conn, queue_id) or {}
    ok = (
        ctl.coerce_text(queue_item.get("state")) == "pending_main"
        and ctl.coerce_text(first_review.get("reviewReasoningEffort")) == "high"
        and ctl.coerce_text(first_surface.get("reviewReasoningState")) == "pending_xhigh_rerun"
        and ctl.coerce_text(queue_item_after_reconcile.get("mainReviewId")) == ""
        and ctl.coerce_text(reconcile_surface.get("reviewReasoningState")) == "pending_xhigh_rerun"
        and ctl.coerce_text(final_queue.get("state")) == "message_queued"
        and ctl.coerce_text(final_review.get("reviewReasoningEffort")) == "xhigh"
        and message_count(conn, queue_id) == 1
    )
    return TestResult(
        "meaningful_pending_xhigh_rerun",
        ok,
        f"firstState={queue_item.get('state')} firstEffort={first_review.get('reviewReasoningEffort')} reconciledMain={queue_item_after_reconcile.get('mainReviewId')} finalState={final_queue.get('state')} finalEffort={final_review.get('reviewReasoningEffort')}",
    )


def selective_xhigh_case() -> TestResult:
    ok = (
        codex_review.reasoning_effort_for_requirement_class("operator_facing_boundary_crossing") == "xhigh"
        and codex_review.reasoning_effort_for_requirement_class("meaningful_non_automated") == "xhigh"
        and codex_review.reasoning_effort_for_requirement_class("") == "xhigh"
    )
    return TestResult(
        "selective_xhigh_mapping",
        ok,
        f"boundary={codex_review.reasoning_effort_for_requirement_class('operator_facing_boundary_crossing')} internal={codex_review.reasoning_effort_for_requirement_class('meaningful_non_automated')}",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Main review state machine selftest")
    _ = parser.parse_args()

    results = [
        approval_positive_case(),
        approval_hold_case(),
        checkin_reconcile_and_ready_case(),
        dream_positive_case(),
        invalid_contract_case(),
        meaningful_pending_xhigh_rerun_case(),
        selective_xhigh_case(),
    ]
    passed = sum(1 for item in results if item.ok)
    total = len(results)
    status = "PASS" if passed == total else "FAIL"
    print(
        json.dumps(
            {
                "status": status,
                "passed": passed,
                "total": total,
                "tests": [{"name": item.name, "ok": item.ok, "detail": item.detail} for item in results],
            },
            ensure_ascii=True,
            indent=2,
        )
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
