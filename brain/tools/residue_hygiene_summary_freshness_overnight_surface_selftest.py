#!/usr/bin/env python3
"""Residue hygiene + summary freshness + overnight operator surfacing selftest."""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import tempfile
import uuid
from datetime import timedelta
from typing import Any

import me_anna_11d
import me_anna_ctl_core
import me_anna_temporal_law


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def run_controller_command(workspace: pathlib.Path, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    script = pathlib.Path(__file__).resolve().with_name("me_anna_ctl_core.py")
    proc = subprocess.run(
        ["python", "-X", "utf8", str(script), "--workspace", str(workspace), command],
        cwd=str(workspace),
        input=json.dumps(payload or {}, ensure_ascii=True),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{command} exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()}")
    parsed: dict[str, Any] = {}
    for raw in (proc.stdout or "").splitlines():
        line = raw.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        candidate = json.loads(line)
        if isinstance(candidate, dict):
            parsed = candidate
    if not parsed:
        raise RuntimeError(f"{command} produced no JSON payload")
    return parsed


def seed_opportunity(
    workspace: pathlib.Path,
    *,
    opportunity_id: str,
    source_ref: str,
    opened_at: str,
    summary: str,
    severity: str,
) -> None:
    append_jsonl(
        workspace / me_anna_11d.LEARNING_OPPORTUNITIES_REL,
        {
            "opportunityId": opportunity_id,
            "sourceLane": "main",
            "sessionKey": "agent:main:test",
            "turnId": f"turn-{opportunity_id}",
            "opportunityClass": "outbound_action_miss",
            "targetSubsystem": "operator_action_bridge",
            "candidateClass": "reply_surface_overlay",
            "rawPromptPreview": "test outbound action miss",
            "evidenceRefs": [f"proof:{opportunity_id}"],
            "severity": severity,
            "openedAt": opened_at,
            "status": "open",
            "sourceRef": source_ref,
            "summary": summary,
        },
    )


def build_packet(packet_id: str, significance: float) -> dict[str, Any]:
    return {
        "kind": "headvoice_packet_v1",
        "id": packet_id,
        "significance": significance,
        "confidence": significance,
        "question_for_main": "Should this overnight reflection surface outward?",
        "proposals": [
            {
                "title": "Overnight reflection surfaced",
                "why": "The overnight reflection stayed bounded and evidence-backed.",
                "suggested_next_step": {"summary": "Review whether this should become one operator-facing message."},
            }
        ],
        "internal_monologue": [{"a": "I noticed a compact relationship-relevant pattern that may merit one bounded message."}],
    }


def deterministic_backvoice_review(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {
        "reviewId": f"bv-{uuid.uuid4().hex[:12]}",
        "status": "pass",
        "decision": "accept",
        "disposition": "escalate",
        "summary": "This overnight reflection is coherent enough to send through normal main review.",
        "nextAction": "Let main decide if one bounded operator-facing message is warranted.",
        "confidence": 0.92,
        "evidencePaths": ["brain/_state/lifecycle/overnight-reflection-state.json"],
    }


def deterministic_main_review(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {
        "status": "pass",
        "decision": "promote_important",
        "operatorSummary": "I woke with one bounded thought worth surfacing: steady follow-through matters more than dramatic claims.",
        "whyNow": "The overnight reflection crossed the operator-surface threshold and no conflicting live pressure is stronger.",
        "boundedNextAction": "Receive this as one bounded overnight reflection only.",
        "stopBoundary": "No further automatic follow-up is implied.",
        "memoryImpact": "none",
        "commitmentHandling": "none",
        "coherenceImpact": "The reflection is consistent with current runtime truth and should stay bounded to one message.",
        "reviewRequirementClass": "",
        "contractSatisfied": True,
        "reviewAuthorityState": "authoritative",
        "reviewContractVersion": me_anna_ctl_core.MAIN_REVIEW_CONTRACT_VERSION,
        "policyFingerprint": me_anna_ctl_core.current_main_review_policy_fingerprint(),
        "reasoningEffort": "xhigh",
        "requiredReasoningEffort": "xhigh",
        "reviewReasoningState": "satisfied",
        "rawText": "deterministic main review selftest",
        "evidencePaths": ["brain/_state/lifecycle/overnight-reflection-state.json"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Residue hygiene + summary freshness + overnight operator surfacing selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.parse_args()

    failures: list[str] = []

    with tempfile.TemporaryDirectory(prefix="residue-freshness-overnight-", ignore_cleanup_errors=True) as temp_dir:
        workspace = pathlib.Path(temp_dir) / "workspace"
        workspace.mkdir(parents=True, exist_ok=True)

        now_dt = me_anna_temporal_law.now_dt().replace(microsecond=0)
        recent_a = now_dt - timedelta(hours=2)
        recent_b = now_dt - timedelta(hours=1)
        historical = now_dt - timedelta(days=8)

        seed_opportunity(
            workspace,
            opportunity_id="opp-duplicate-001",
            source_ref="oa-same-001",
            opened_at=recent_a.isoformat().replace("+00:00", "Z"),
            summary="Outbound action miss should stay deduped in live learning priorities.",
            severity="high",
        )
        seed_opportunity(
            workspace,
            opportunity_id="opp-duplicate-002",
            source_ref="oa-same-001",
            opened_at=recent_b.isoformat().replace("+00:00", "Z"),
            summary="Outbound action miss should stay deduped in live learning priorities.",
            severity="critical",
        )
        seed_opportunity(
            workspace,
            opportunity_id="opp-historical-001",
            source_ref="oa-old-001",
            opened_at=historical.isoformat().replace("+00:00", "Z"),
            summary="Old historical residue should age out of live learning priorities.",
            severity="medium",
        )

        rollup = me_anna_11d.build_opportunity_rollup_state(workspace)
        me_anna_11d.write_opportunity_state(workspace, rollup)
        expect(int(rollup.get("openAggregateCount") or 0) == 1, "duplicate opportunity rows should collapse into one live aggregate group", failures)
        expect(int(rollup.get("duplicateSuppressedCount") or 0) == 1, "one duplicate opportunity row should be suppressed from live summaries", failures)
        expect(int(rollup.get("historicalSuppressedCount") or 0) == 1, "one stale opportunity group should be demoted to historical residue", failures)
        groups = rollup.get("recentOpenOpportunityGroups") if isinstance(rollup.get("recentOpenOpportunityGroups"), list) else []
        expect(len(groups) == 1, "only one live opportunity group should remain after residue cleanup", failures)
        expect(str((groups[0] or {}).get("repeatCount") or "") == "2", "live opportunity group should retain repeat count", failures)

        runtime = me_anna_ctl_core.default_runtime_state(me_anna_ctl_core.load_policy(workspace))
        runtime = me_anna_ctl_core.apply_11d_runtime_state(workspace, runtime)
        runtime["ordinaryTurnConsultTruthSummary"] = "Fresh ordinary-turn consult truth should replace stale residue."
        runtime["selfTopologySummary"] = {
            "implementationSummary": "Fresh implementation summary from live topology.",
            "evolutionNeedSummary": "Fresh evolution need summary from live topology.",
        }
        self_model = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
        duplicate_priority = "Outbound action miss should stay deduped in live learning priorities."
        self_model["implementationSummary"] = "stale implementation residue"
        self_model["evolutionNeedSummary"] = "stale evolution residue"
        self_model["ordinaryTurnConsultTruthSummary"] = "stale consult residue"
        self_model["currentPriorities"] = [duplicate_priority, duplicate_priority]
        runtime["selfModel"] = self_model
        runtime = me_anna_ctl_core.apply_summary_freshness_runtime_state(workspace, runtime, persist=True)
        freshness_state = runtime.get("summaryFreshnessState") if isinstance(runtime.get("summaryFreshnessState"), dict) else {}
        refreshed_model = runtime.get("selfModel") if isinstance(runtime.get("selfModel"), dict) else {}
        refreshed_priorities = me_anna_ctl_core.coerce_string_list(refreshed_model.get("currentPriorities"), max_items=8)
        expect(int(freshness_state.get("liveOpportunityAggregateCount") or 0) == 1, "summary freshness state should track live aggregate opportunity count", failures)
        expect(int(freshness_state.get("suppressedDuplicateOpportunityCount") or 0) == 1, "summary freshness state should track duplicate suppression count", failures)
        expect(int(freshness_state.get("suppressedHistoricalOpportunityCount") or 0) == 1, "summary freshness state should track historical suppression count", failures)
        expect(str(refreshed_model.get("implementationSummary") or "") == "Fresh implementation summary from live topology.", "fresh implementation summary should replace stale self-model residue", failures)
        expect(str(refreshed_model.get("evolutionNeedSummary") or "") == "Fresh evolution need summary from live topology.", "fresh evolution need summary should replace stale self-model residue", failures)
        expect(str(refreshed_model.get("ordinaryTurnConsultTruthSummary") or "") == "Fresh ordinary-turn consult truth should replace stale residue.", "fresh ordinary-turn consult truth should replace stale self-model residue", failures)
        expect(refreshed_priorities.count(duplicate_priority) == 1, "current priorities should not keep duplicate copies of the same live miss aggregate", failures)
        expect((workspace / me_anna_summary_path()).exists(), "summary freshness state file should be written", failures)

        write_json(
            workspace / me_anna_ctl_core.LAST_USER_ACTIVITY_REL,
            {
                "ts": (now_dt - timedelta(hours=6)).isoformat().replace("+00:00", "Z"),
                "updatedAt": (now_dt - timedelta(hours=6)).isoformat().replace("+00:00", "Z"),
                "textPreview": "sleep soon",
            },
        )

        status_result = run_controller_command(workspace, "status")
        recover_result = run_controller_command(workspace, "recover")
        expect(bool(status_result.get("learningResidueSummary")), "status should expose learningResidueSummary", failures)
        expect(isinstance(status_result.get("summaryFreshnessState"), dict), "status should expose summaryFreshnessState", failures)
        expect(bool(status_result.get("summaryFreshnessSummary")), "status should expose summaryFreshnessSummary", failures)
        expect(bool(recover_result.get("learningResidueSummary")), "recover should expose learningResidueSummary", failures)
        expect(isinstance(recover_result.get("summaryFreshnessState"), dict), "recover should expose summaryFreshnessState", failures)
        expect(bool(recover_result.get("summaryFreshnessSummary")), "recover should expose summaryFreshnessSummary", failures)

        packet_id = "pkt-overnight-operator-001"
        write_json(workspace / me_anna_ctl_core.HEADVOICE_LATEST_REL, build_packet(packet_id, 0.91))
        overnight_state = me_anna_ctl_core.record_overnight_reflection_result(
            workspace,
            {
                "status": "PASS",
                "mode": "unsolicited",
                "reason": "idle_triggered",
                "dispatchId": "dispatch-overnight-operator-001",
                "emittedId": packet_id,
                "providerRef": "openai-codex",
                "pendingQueryBacklogCount": 0,
                "oldestPendingQueryCreatedAt": "",
                "bypassedPendingQueryBacklog": False,
            },
            source_ref="residue_hygiene_summary_freshness_overnight_surface_selftest",
            session_key="agent:main:heartbeat-monitor",
        )
        queue_id = str(overnight_state.get("lastQueueId") or "")
        expect(str(overnight_state.get("lastOutcome") or "") == "produced", "overnight operator-surface test should produce a reflection", failures)
        expect(bool(overnight_state.get("surfacedToMain")), "high-significance overnight reflection should still surface to main", failures)
        expect(bool(overnight_state.get("operatorSurfaceEligible")), "high-significance overnight reflection should become operator-surface eligible when gates pass", failures)
        expect(str(overnight_state.get("operatorSurfaceState") or "") == "queued_for_review", "operator-eligible overnight reflection should queue for review, not direct-send", failures)
        expect(bool(queue_id), "operator-eligible overnight reflection should record a queue id", failures)

        conn = me_anna_ctl_core.connect_db(workspace)
        try:
            queue_item = me_anna_ctl_core.fetch_idle_queue_item(conn, queue_id) or {}
            queue_detail = queue_item.get("detail") if isinstance(queue_item.get("detail"), dict) else {}
            expect(bool(queue_detail.get("operatorSurfaceCandidate")), "overnight queue detail should tag operatorSurfaceCandidate", failures)
            expect(not bool(conn.execute("SELECT COUNT(*) FROM operator_messages;").fetchone()[0]), "overnight reflection should not create operator messages directly before review", failures)

            original_backvoice_review = me_anna_ctl_core.run_idle_backvoice_review
            original_main_review = me_anna_ctl_core.run_main_idle_review
            try:
                me_anna_ctl_core.run_idle_backvoice_review = deterministic_backvoice_review
                me_anna_ctl_core.run_main_idle_review = deterministic_main_review
                drain_result = me_anna_ctl_core.idle_deliberation_drain_internal(
                    argparse.Namespace(workspace=str(workspace)),
                    {"queueId": queue_id, "maxItems": 1},
                )
            finally:
                me_anna_ctl_core.run_idle_backvoice_review = original_backvoice_review
                me_anna_ctl_core.run_main_idle_review = original_main_review

            expect(str(drain_result.get("status") or "") == "PASS", "idle deliberation drain should succeed for overnight operator-surface candidate", failures)
            refreshed_queue = me_anna_ctl_core.fetch_idle_queue_item(conn, queue_id) or {}
            expect(str(refreshed_queue.get("state") or "") == "message_queued", "accepted overnight operator-surface candidate should end in message_queued", failures)
            message_count = int(conn.execute("SELECT COUNT(*) FROM operator_messages;").fetchone()[0] or 0)
            expect(message_count == 1, "accepted overnight operator-surface candidate should create exactly one operator message", failures)
            refreshed_overnight = me_anna_ctl_core.load_overnight_reflection_state(workspace)
            expect(str(refreshed_overnight.get("operatorSurfaceState") or "") == "message_queued", "overnight state should track operator-surface message_queued transition", failures)
            expect(bool(str(refreshed_overnight.get("operatorSurfaceOperatorMessageId") or "")), "overnight state should record the created operator message id", failures)
        finally:
            conn.close()

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print("PASS: residue hygiene + summary freshness + overnight operator surfacing selftest")
    return 0


def me_anna_summary_path() -> pathlib.Path:
    return me_anna_ctl_core.pathlib.Path("brain") / "_state" / "lifecycle" / "summary-freshness-state.json"


if __name__ == "__main__":
    raise SystemExit(main())
