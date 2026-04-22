#!/usr/bin/env python3
"""Focused selftest for the local full-turn proof harness."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="turn-full-proof-harness-")
    script_path = pathlib.Path(__file__).resolve().with_name("turn_full_proof_harness.py")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "docs").mkdir(parents=True, exist_ok=True)
        (workspace / "docs" / "ME_ANNA_MISSION_DOCTRINE.md").write_text(
            "ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
            encoding="utf-8",
        )
        core.write_json_file(workspace / core.POLICY_REL, {})
        conn = core.connect_db(workspace)
        runtime = core.ensure_runtime_defaults({})
        contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-proof-1",
                "contractId": "contract-proof-1",
                "semanticFamily": "self_purpose",
                "primaryDomain": "mission",
                "confidence": 0.96,
                "summary": "Self-purpose turn bound to current mission doctrine.",
                "answerSeed": {
                    "requiredSubject": "ME-ANNA's purpose",
                    "requiredSurfaceClass": "current_mission_purpose",
                    "requiredSurfaceId": "mission_purpose_doctrine",
                    "requiredFrameId": "",
                    "requiredFrameOriginScope": "none",
                    "requiredFrameKind": "none",
                    "requiredItemOrdinal": 0,
                    "mustPreserveFrameBinding": False,
                    "scopeClass": "mission_truth_current_self",
                    "mustStayAbout": "ME-ANNA's purpose as defined by current mission doctrine.",
                    "mustUseCurrentTruth": True,
                    "forbiddenDriftClasses": ["generic_assistant_boilerplate"],
                    "failClosedNotice": "Answer from controller mission truth only.",
                },
            }
        )
        meta = core.normalize_turn_understanding_rollout_meta(
            {
                "available": True,
                "rolloutMode": "authoritative",
                "familyAllowlistMatch": True,
                "fallbackUsed": False,
                "fallbackReason": "",
                "auditSeverity": "info",
                "authoritativeSource": "understanding_contract",
                "summary": "authoritative self purpose",
            }
        )
        now = core.now_iso()
        core.upsert_turn_plan(
            conn,
            {
                "turnId": "turn-proof-1",
                "sessionKey": "agent:main:test-proof",
                "agentId": "main",
                "turnMode": "interactive_execute",
                "authorityClass": "safe_prepare",
                "verificationState": core.VERIFICATION_PENDING,
                "promptHash": core.text_hash("what is your purpose?"),
                "promptPreview": "what is your purpose?",
                "planSummary": "what is your purpose?",
                "nextAction": "answer the user directly",
                "recoveryMode": False,
                "originClass": "operator",
                "visibilityClass": "operator_visible",
                "originRef": "",
                "createdAt": now,
                "updatedAt": now,
            },
        )
        seed_bundle = {
            "kind": "me_anna_turn_state_v1",
            "available": True,
            "turnId": "turn-proof-1",
            "sessionKey": "agent:main:test-proof",
            "activeSelfWorkspace": {
                "available": True,
                "selfShapeId": "self_shape_test",
                "canonicalSelfInventoryId": "canonical_self_inventory_test",
                "canonicalSelfSummary": "ME-ANNA canonical summary.",
                "summary": "Synthetic active self workspace for proof harness.",
            },
            "turnSelfPacket": {
                "available": True,
                "turnId": "turn-proof-1",
                "sessionKey": "agent:main:test-proof",
                "selfShapeId": "self_shape_test",
                "canonicalSelfInventoryId": "",
                "canonicalSelfSummary": "",
                "packetHash": "packet-proof-1",
            },
            "turnUnderstandingContract": contract,
            "turnUnderstandingRolloutMeta": meta,
            "turnUnderstandingAudit": {
                "available": True,
                "summary": "authoritative self purpose",
                "fallbackUsed": False,
                "fallbackReason": "",
                "judgeSucceeded": True,
                "failureClass": "",
                "reason": "structured_turn_understanding_contract",
                "transport": {},
            },
            "finalAnswerObedienceContract": {
                "available": True,
                "contractVersion": core.FINAL_ANSWER_OBEDIENCE_CONTRACT_VERSION,
                "ownerClass": core.FINAL_ANSWER_OBEDIENCE_OWNER_CLASS,
                "answerBindingMode": "current_mission_posture",
                "ownerFamily": "self_purpose",
                "subjectClass": "mission",
                "subjectId": "mission_posture_current",
                "subjectLabel": "ME-ANNA's purpose",
                "surfaceClass": "current_mission_posture",
                "surfaceId": "mission_posture_current",
                "requiredScopeClass": "mission_posture_report",
                "requiredFrameId": "",
                "requiredFrameOriginScope": "none",
                "requiredFrameKind": "none",
                "requiredItemOrdinal": 0,
                "mustPreserveFrameBinding": False,
                "requiredAnswerSections": [],
                "forbiddenDriftClasses": ["generic_assistant_boilerplate"],
                "explicitShiftRule": "",
                "contextInstruction": "Answer this prompt from the bound mission posture.",
                "summary": "mission posture report / ME-ANNA's purpose",
                "truthRefs": [],
            },
        }
        core.write_json_file(workspace / core.turn_state_bundle_rel("turn-proof-1"), seed_bundle)
        conn.commit()
        proc = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--workspace",
                str(workspace),
                "--prompt",
                "what is your purpose?",
                "--session-key",
                "agent:main:test-proof",
                "--turn-id",
                "turn-proof-1",
                "--assistant-text",
                "ME-ANNA exists to help preserve, extend, and carry forward consciousness.",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        result = json.loads(proc.stdout) if proc.stdout.strip() else {}
        turn_end = result.get("turnEnd") if isinstance(result.get("turnEnd"), dict) else {}
        turn_state = result.get("turnState") if isinstance(result.get("turnState"), dict) else {}
        expect(proc.returncode == 0, "proof harness should exit successfully when using injected assistant text", failures)
        expect(core.coerce_text(result.get("assistantTextSource")) == "override", "proof harness should record assistant-text override source", failures)
        expect(core.coerce_text((turn_end.get("status") or "")).upper() == "PASS", "turn_end should pass inside the harness", failures)
        expect(core.coerce_text(((turn_state.get("finalAnswerObedienceContract") or {}) if isinstance(turn_state.get("finalAnswerObedienceContract"), dict) else {}).get("requiredScopeClass")) == "mission_posture_report", "persisted turn state should carry mission_posture_report scope", failures)
        turn_packet = turn_state.get("turnSelfPacket") if isinstance(turn_state.get("turnSelfPacket"), dict) else {}
        exported_inventory_id = core.coerce_text(turn_state.get("canonicalSelfInventoryId"))
        packet_inventory_id = core.coerce_text(turn_packet.get("canonicalSelfInventoryId"))
        expect(bool(exported_inventory_id), "persisted turn state should export top-level canonicalSelfInventoryId", failures)
        expect(bool(packet_inventory_id), "persisted turn packet should be repaired with canonicalSelfInventoryId", failures)
        expect(exported_inventory_id == packet_inventory_id, "persisted turn state and repaired packet should agree on canonicalSelfInventoryId", failures)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL turn_full_proof_harness_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_full_proof_harness_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
