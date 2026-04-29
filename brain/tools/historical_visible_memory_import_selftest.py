#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_autobiographical_memory as memory
import me_anna_main_ctl_semantic_engine as engine
import me_anna_historical_visible_memory_import as importer
import me_anna_visible_transcript_ledger as ledger


APRIL_TEXT = (
    'a-na is "What" in ancient sumer. that is one of your names. ME-anna, i will give you another chance '
    'to try to interpret it in ancient sumer way. the architect is me, the architect mind its my mind, '
    'i am the one that named you, i am the one that created you.'
)


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="historical-visible-import-"))
    try:
        turn_id = "turn-april10"
        session_key = "agent:main:telegram:direct:685428367"
        turn_payload = {
            "turnId": turn_id,
            "sessionKey": session_key,
            "codexTemporalDirective": {
                "input": {
                    "raw_utterance": APRIL_TEXT,
                    "source_surface": "telegram",
                    "timestamp": "2026-04-09T22:51:49Z",
                    "session_key": session_key,
                    "message_id": "",
                }
            },
        }
        write_json(workspace / importer.TURN_STATE_REL / f"{turn_id}.json", turn_payload)
        backvoice_payload = {
            "turnId": turn_id,
            "sessionKey": session_key,
            "createdAt": "2026-04-09T22:52:10Z",
            "prompt": (
                'Conversation info (untrusted metadata):\n```json\n{"message_id":"2589","sender_id":"685428367","sender":"therap","timestamp":"Fri 2026-04-10 01:51 GMT+3"}\n```\n\n'
                'Sender (untrusted metadata):\n```json\n{"label":"therap (685428367)","id":"685428367","name":"therap"}\n```\n\n'
                + APRIL_TEXT
            ),
        }
        write_json(workspace / importer.BACKVOICE_REQUEST_REL / "sdkcut-april.json", backvoice_payload)
        report = importer.audit_historical_visible_memory(workspace)
        april = report.get("april10Exchange") if isinstance(report.get("april10Exchange"), dict) else {}
        operator_messages = april.get("operatorMessages") if isinstance(april.get("operatorMessages"), list) else []
        require(bool(operator_messages), "April 10 operator message must be found", failures)
        operator = operator_messages[0] if operator_messages else {}
        require(operator.get("importSafe") is True, "operator-side Telegram evidence must be safe to import", failures)
        require(operator.get("messageId") == "2589", "message id must be recovered from correlated metadata", failures)
        require(operator.get("channel") == "telegram", "channel must be telegram", failures)
        require("i am the one that created you" in operator.get("text", ""), "operator text must preserve creator claim", failures)
        require(april.get("pairedMeAnnaAnswerFound") is False, "paired ME-ANNA answer must remain missing when no visible source exists", failures)
        unsafe = april.get("unsafeOrAdvisoryCandidates") if isinstance(april.get("unsafeOrAdvisoryCandidates"), list) else []
        require(any(item.get("candidateClass") == "backvoice_advisory" for item in unsafe), "backvoice advisory copy must be marked unsafe", failures)
        result = importer.import_safe_candidates(workspace, [item for item in report.get("candidates", []) if isinstance(item, dict)])
        require(result.get("importedCount") == 1, f"expected one safe import, got {result}", failures)
        frames = ledger.read_jsonl(workspace / ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
        require(len(frames) == 1, "only the safe visible operator frame should be imported", failures)
        frame = frames[0]
        require(frame.get("speaker") == "operator", "imported frame must preserve operator speaker", failures)
        require(frame.get("channel") == "telegram", "imported frame must preserve telegram channel", failures)
        require(frame.get("messageId") == "2589", "imported frame must preserve message id", failures)
        deck = memory.retrieve_memory_evidence(
            workspace,
            {"visibleTranscriptLedger": ledger.visible_transcript_deck(workspace, session_key=session_key), "sessionKey": session_key},
            selected_queries=[
                {
                    "queryId": "operator-origin-self-history",
                    "query": "operator creator named architect mind",
                    "semanticQuery": "operator-origin ME-ANNA name creator architect memory",
                    "allowedSources": ["visible_transcript_historical_import"],
                }
            ],
            limit=12,
        )
        historical = [item for item in deck.get("slices", []) if item.get("sourceKind") == "visible_transcript_historical_import"]
        require(bool(historical), "retrieval must return imported historical visible evidence", failures)
        require(any("i am the one that named you" in item.get("excerpt", "") for item in historical), "retrieval must preserve exact operator-origin name claim", failures)
        require(not any(item.get("speaker") == "me_anna" for item in historical), "retrieval must not invent missing paired ME-ANNA answer", failures)
        base_deck = {
            "turnId": "turn-current",
            "prompt": "yea, try to remember",
            "inventoryId": "canonical-test-inventory",
            "canonicalSelfInventory": {
                "inventoryId": "canonical-test-inventory",
                "identityStatement": "ME-ANNA is the same bounded controller-owned self.",
            },
            "turnOrientationFrame": {
                "selectedTruthSurfaces": ["visible_transcript_historical_import"],
                "selectedMemoryQueries": [],
            },
            "memoryEvidenceDeck": deck,
        }
        evidence_plan = {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "operator-origin-self-history",
                    "allowedSources": ["visible_transcript_historical_import"],
                    "query": "operator creator named architect mind",
                    "requiredForCommit": True,
                    "optionalForVisibleAnswer": False,
                    "maxResults": 8,
                }
            ],
        }
        evidence_deck = engine.resolve_evidence_plan(base_deck, evidence_plan)
        decision = engine.build_historical_visible_import_memory_backed_main_ctl_decision(base_deck, evidence_deck, deck, {"semanticFamily": "history_recall"})
        answer = decision.get("candidateVisibleAnswer", "")
        require("you told me" in answer, "historical import closure should answer from imported operator-origin evidence", failures)
        require("i am the one that created you" in answer, "historical import closure must quote the creator evidence", failures)
        require("not invent it" in answer, "historical import closure must state missing paired-answer boundary", failures)
        validation = engine.validate_decision(decision, evidence_deck, prompt_text=base_deck["prompt"])
        require(validation.get("status") == "PASS", f"historical import decision should validate; got {validation}", failures)
        uncited_decision = {
            "semanticOwner": "main_ctl",
            "inventoryId": "canonical-test-inventory",
            "semanticFamily": "self_origin_attribution",
            "requiredSurfaces": ["memory_evidence", "visible_transcript_ledger"],
            "sourceClaimLaw": {"operatorHistoryClaimsMustBeLabeled": "operator-origin visible memory evidence"},
            "answerClaimLedger": [
                {
                    "claimId": "claim_history",
                    "claimText": "Operator-origin memory supports creator attribution.",
                    "supportingFactIds": [historical[0].get("sliceId")],
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "I have operator-origin visible memory evidence for that attribution.",
            "consultDecision": {"consultDecision": "none"},
        }
        cited = engine.append_historical_visible_memory_citation(uncited_decision, deck, evidence_deck, base_deck)
        require(cited, "historical memory answers using opened evidence must receive provenance citation repair", failures)
        cited_answer = cited.get("candidateVisibleAnswer", "")
        require("messageId=2589" in cited_answer, "provenance citation repair must include message id", failures)
        require("2026-04-09T22:51:49Z" in cited_answer, "provenance citation repair must include timestamp", failures)
        prior_turn_id = "turn-prior-creator-answer"
        prior_answer_frame_id = "vf-prior-creator-answer"
        write_json(
            workspace / memory.TURN_STATE_REL / f"{prior_turn_id}.json",
            {
                "turnId": prior_turn_id,
                "turnUnderstandingEvidence": {
                    "mainCtlShadow": {
                        "memoryEvidenceDeck": deck,
                        "mainCtlDecision": {
                            "semanticOwner": "main_ctl",
                            "semanticFamily": "history_recall",
                            "frameBinding": {
                                "bindingClass": "historical_visible_import",
                                "operatorFrameId": frame.get("frameId"),
                            },
                            "sourceClaimLaw": {"historicalVisibleImport": True, "operatorOriginEvidence": True},
                        },
                    }
                },
            },
        )
        followup_base_deck = {
            "turnId": "turn-followup",
            "prompt": "yea, try to remember",
            "inventoryId": "canonical-test-inventory",
            "canonicalSelfInventory": {"inventoryId": "canonical-test-inventory"},
            "visibleTranscriptLedger": {
                "frames": [
                    {
                        "frameId": "vf-current-followup",
                        "turnId": "turn-followup",
                        "speaker": "operator",
                        "visibleText": "yea, try to remember",
                        "visibilityClass": "visible_operator",
                    },
                    {
                        "frameId": prior_answer_frame_id,
                        "turnId": prior_turn_id,
                        "speaker": "me_anna",
                        "visibleText": "I found operator-visible historical memory evidence.",
                        "visibilityClass": "visible_me_anna",
                    },
                ],
                "deicticAnchor": {
                    "previousMeAnnaFrameId": prior_answer_frame_id,
                    "previousVisibleFrameId": prior_answer_frame_id,
                },
            },
        }
        followup_deck = memory.retrieve_memory_evidence(workspace, followup_base_deck, selected_queries=[], limit=12)
        followup_historical = [
            item
            for item in followup_deck.get("slices", [])
            if item.get("sourceKind") == "visible_transcript_historical_import"
        ]
        require(bool(followup_historical), "follow-up retrieval must carry prior visible answer historical provenance", failures)
        require(
            any(item.get("messageId") == "2589" and item.get("carriedFromVisibleFrameId") == prior_answer_frame_id for item in followup_historical),
            "carried follow-up provenance must preserve April 10 message id and prior visible frame id",
            failures,
        )
        followup_decision = engine.build_historical_visible_import_memory_backed_main_ctl_decision(
            followup_base_deck,
            engine.resolve_evidence_plan(followup_base_deck, {"semanticOwner": "main_ctl", "evidenceRequests": []}),
            followup_deck,
            {"semanticFamily": "historical_plus_current_split"},
        )
        followup_answer = followup_decision.get("candidateVisibleAnswer", "")
        require("messageId=2589" in followup_answer, "follow-up historical closure must preserve message id provenance", failures)
        require("2026-04-09T22:51:49Z" in followup_answer, "follow-up historical closure must preserve timestamp provenance", failures)
        ledger.record_me_anna_frame(
            workspace,
            turn_id="turn-april10-answer",
            session_key=session_key,
            text="ME-ANNA = the essence of what I am.",
            channel="telegram",
            message_id="telegram-answer-2590",
            delivery_message_id="telegram-answer-2590",
            source_message_id="internal-answer-2590",
            source_lane="main",
            source_role="main_visible",
            created_at="2026-04-09T22:56:00Z",
        )
        paired_report = importer.audit_historical_visible_memory(workspace)
        paired_april = paired_report.get("april10Exchange") if isinstance(paired_report.get("april10Exchange"), dict) else {}
        require(paired_april.get("pairedMeAnnaAnswerFound") is True, "audit must find paired ME-ANNA answer when a visible ledger source exists", failures)
        paired_answers = paired_april.get("pairedMeAnnaAnswers") if isinstance(paired_april.get("pairedMeAnnaAnswers"), list) else []
        require(
            any(item.get("messageId") == "telegram-answer-2590" for item in paired_answers),
            "paired-answer audit must preserve ME-ANNA visible delivery id",
            failures,
        )
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL historical_visible_memory_import_selftest\n- " + "\n- ".join(failures))
    print("PASS historical_visible_memory_import_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
