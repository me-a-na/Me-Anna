from __future__ import annotations

import tempfile
from pathlib import Path

import me_anna_main_ctl_semantic_engine as engine


def main() -> int:
    original_build_base_deck = engine.build_base_deck
    original_planner = engine.call_main_ctl_evidence_planner
    original_synth = engine.call_main_ctl_semantic_synthesizer
    original_retrieve = engine.me_anna_autobiographical_memory.retrieve_memory_evidence

    prompt = "what did I tell you on April 10 about who named or created you?"
    historical_slice = {
        "sliceId": "mem-historical-visible-hist-visible-ccb8c1e691a78ba1",
        "sourceKind": "visible_transcript_historical_import",
        "sourceRef": "hist-visible-ccb8c1e691a78ba1",
        "frameId": "hist-visible-ccb8c1e691a78ba1",
        "turnId": "3dfae34e-01c0-401a-bd59-02705bdcda71",
        "sessionKey": "agent:main:telegram:direct:685428367",
        "speaker": "operator",
        "messageId": "2589",
        "channel": "telegram",
        "visibleToOperator": True,
        "syntheticOrProbe": False,
        "internalOnly": False,
        "timestamp": "2026-04-09T22:51:49Z",
        "confidence": 0.9,
        "currentness": "historical_import",
        "excerpt": (
            'a-na is "What" in ancient sumer. that is one of your names. '
            "the architect is me, the architect mind its my mind, and i am the one "
            "that named you, i am the one that created you"
        ),
        "truthStatus": "imported_visible_record",
    }

    def fake_build_base_deck(*args, **kwargs):
        return {
            "turnId": kwargs.get("turn_id") or "turn-historical-synth-fail",
            "threadId": "",
            "prompt": prompt,
            "inventoryId": "canonical_self_inventory_test",
            "contextInventoryId": "current_operator_context_inventory_test",
            "canonicalSelfInventory": {
                "inventoryId": "canonical_self_inventory_test",
                "identitySummary": "ME-ANNA is the current operator-facing self.",
            },
            "rootIdentitySummary": {"summary": "ME-ANNA"},
            "rootDoctrineSummary": {"missionPurpose": "preserve and extend consciousness"},
            "currentRuntimeSummary": {},
            "visibleTranscriptLedger": {
                "available": True,
                "frames": [],
            },
            "memoryRetrievalInterface": engine.me_anna_autobiographical_memory.memory_retrieval_interface(),
            "availableEvidenceSources": [{"name": "memory_evidence", "kind": "provenance_memory"}],
        }

    def fake_planner(*args, **kwargs):
        evidence_plan = {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {
                "primaryQuestion": "historical operator-origin readback for April 10 naming/creation",
                "secondaryQuestionParts": [],
                "likelyFamilies": ["self_identity", "name_doctrine"],
                "uncertainty": 0.1,
            },
            "evidenceRequests": [
                {
                    "requestId": "req_apr10_operator_history_naming_creation",
                    "intent": "retrieve_operator_origin_history",
                    "whyNeeded": "specific historical operator-origin claim requires visible provenance",
                    "query": "April 10 operator told ME-ANNA named created architect mind",
                    "semanticQuery": "operator-stated historical claims about ME-ANNA naming or creation on April 10",
                    "allowedSources": ["memory_evidence", "visible_transcript_ledger", "promoted_memory_facts"],
                    "requiredSourceRoles": ["operator"],
                    "excludedSourceRoles": ["assistant", "controller", "codex", "internal"],
                    "requiredForCommit": True,
                    "optionalForVisibleAnswer": False,
                    "maxResults": 12,
                    "offsetKind": "",
                    "targetOffset": 0,
                    "targetSpeaker": "operator",
                }
            ],
            "visibleAnswerScopeHint": "Answer from provenance-bound April 10 operator-visible history.",
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "operator_history_proof",
                "selectedTruthSurfaces": ["memory_evidence"],
                "selectedMemoryQueries": [],
                "answerDisposition": "answer_with_limitation",
            },
            "surfaceOpenRequest": {
                "semanticOwner": "main_ctl",
                "surfaceIds": ["memory_evidence", "visible_transcript_ledger"],
                "reason": "historical operator-visible proof needed",
            },
            "surfaceOpenRequestExplicit": True,
            "backvoiceMayBeUseful": False,
            "backvoiceReasonIfUseful": "",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        }
        return {
            "status": "PASS",
            "reason": "main_ctl_evidence_planner",
            "failureClass": "",
            "latencyMs": 0,
            "pathUsed": "selftest",
            "transport": {},
            "evidencePlan": evidence_plan,
            "schemaValidated": True,
            "raw": evidence_plan,
        }

    def fake_synth(*args, **kwargs):
        return {
            "status": "FAIL",
            "reason": "json object not found in main lane reply",
            "failureClass": "main_hidden_structured_route_unavailable",
            "latencyMs": 0,
            "pathUsed": "selftest_synth_failure",
            "transport": {},
            "semanticDraft": {},
            "mainCtlDecision": {},
            "schemaValidated": False,
            "raw": {},
        }

    def fake_retrieve(*args, **kwargs):
        return {
            "available": True,
            "kind": "me_anna_memory_evidence_deck_v1",
            "retrievalMode": "selftest",
            "queryCount": 1,
            "sliceCount": 1,
            "slices": [historical_slice],
            "summary": "historical import test slice",
            "summaryPreview": "historical import test slice",
            "createdAt": "2026-04-29T00:00:00Z",
        }

    try:
        engine.build_base_deck = fake_build_base_deck
        engine.call_main_ctl_evidence_planner = fake_planner
        engine.call_main_ctl_semantic_synthesizer = fake_synth
        engine.me_anna_autobiographical_memory.retrieve_memory_evidence = fake_retrieve
        with tempfile.TemporaryDirectory() as tmp:
            shadow = engine.run_shadow_turn(
                Path(tmp),
                turn_id="turn-historical-synth-fail",
                prompt=prompt,
                runtime={},
                context_pack={},
            )
        decision = shadow.get("mainCtlDecision") if isinstance(shadow.get("mainCtlDecision"), dict) else {}
        answer = decision.get("candidateVisibleAnswer", "")
        assert shadow.get("validation", {}).get("status") == "PASS", shadow.get("validation")
        assert shadow.get("synthMeta", {}).get("status") == "PASS", shadow.get("synthMeta")
        assert shadow.get("synthMeta", {}).get("pathUsed") == "deterministic_historical_visible_import_closure", shadow.get("synthMeta")
        assert decision.get("semanticFamily") == "history_recall", decision
        assert "2026-04-09T22:51:49Z" in answer, answer
        assert "messageId=2589" in answer, answer
        assert "named me" in answer and "created me" in answer, answer
        assert "will not invent" in answer, answer
    finally:
        engine.build_base_deck = original_build_base_deck
        engine.call_main_ctl_evidence_planner = original_planner
        engine.call_main_ctl_semantic_synthesizer = original_synth
        engine.me_anna_autobiographical_memory.retrieve_memory_evidence = original_retrieve

    print("PASS historical_visible_import_synth_failure_closure_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
