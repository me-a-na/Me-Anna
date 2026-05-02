#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_autobiographical_memory as memory
import me_anna_main_ctl_semantic_engine as engine
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="autobio-exact-offset-"))
    try:
        session_key = "session-exact-offset"
        answers: dict[int, dict] = {}
        for idx in range(1, 106):
            ledger.record_operator_frame(
                workspace,
                turn_id=f"turn-{idx}",
                session_key=session_key,
                text=f"operator prompt {idx}",
                channel="telegram",
                message_id=f"op-{idx}",
            )
            answers[idx] = ledger.record_me_anna_frame(
                workspace,
                turn_id=f"turn-{idx}",
                session_key=session_key,
                text=f"ME-ANNA exact answer {idx}",
                channel="telegram",
                message_id=f"me-{idx}",
            )
        ledger.record_operator_frame(
            workspace,
            turn_id="turn-current",
            session_key=session_key,
            text="are you the same me-anna as 100 turns ago? what exactly did you say then?",
            channel="telegram",
            message_id="op-current",
        )
        base_deck = {
            "sessionKey": session_key,
            "visibleTranscriptLedger": ledger.visible_transcript_deck(workspace, session_key=session_key, limit=12),
        }
        deck = memory.retrieve_memory_evidence(
            workspace,
            base_deck,
            selected_queries=[
                {
                    "queryId": "default-zero-offset-ignored",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "conversation_turn",
                    "targetOffset": 0,
                    "whyNeeded": "zero is a schema default and must not trigger exact-offset recall",
                },
                {
                    "queryId": "exact-answer-100",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "me_anna_answer",
                    "targetOffset": 100,
                    "targetSpeaker": "me_anna",
                    "whyNeeded": "operator asked for exact visible answer at a historical offset",
                },
                {
                    "queryId": "exact-turn-100",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "conversation_turn",
                    "targetOffset": 100,
                    "whyNeeded": "operator asked what we were talking about at a historical offset",
                },
            ],
            limit=12,
        )
        slices = deck.get("slices") if isinstance(deck.get("slices"), list) else []
        exact_answer = next((item for item in slices if item.get("offsetKind") == "me_anna_answer" and item.get("offsetValue") == 100), {})
        turn_slices = [item for item in slices if item.get("offsetKind") == "conversation_turn" and item.get("offsetValue") == 100]
        zero_slices = [item for item in slices if item.get("offsetValue") == 0]
        require({item.get("sourceKind") for item in slices} == {"visible_transcript_exact_offset"}, "exact-offset-only retrieval must not drag unrelated historical/import memory slices", failures)
        require(all(item.get("channel") == "telegram" for item in [exact_answer, *turn_slices] if item), "exact offset slices must preserve Telegram channel", failures)
        require(exact_answer.get("excerpt") == "ME-ANNA exact answer 6", "100th previous ME-ANNA answer should be exact answer 6 after 105 answers plus current operator", failures)
        require(exact_answer.get("frameId") == answers[6].get("frameId"), "exact answer slice must carry the correct frame id", failures)
        require(bool(exact_answer.get("timestamp")), "exact answer slice must carry timestamp provenance", failures)
        require(any(item.get("speaker") == "operator" and item.get("excerpt") == "operator prompt 6" for item in turn_slices), "conversation_turn offset should include paired operator prompt", failures)
        require(any(item.get("speaker") == "me_anna" and item.get("excerpt") == "ME-ANNA exact answer 6" for item in turn_slices), "conversation_turn offset should include paired ME-ANNA answer", failures)
        require(not zero_slices, "schema-default targetOffset=0 must not produce exact-offset slices", failures)
        require(all(item.get("truthStatus") == "exact_visible_record" for item in [exact_answer, *turn_slices] if item), "exact offset slices must be exact visible records", failures)
        short_session_key = "session-exact-offset-short"
        ledger.record_operator_frame(
            workspace,
            turn_id="turn-current-short",
            session_key=short_session_key,
            text="what exactly did you say 100 turns ago?",
            channel="telegram",
            message_id="op-current-short",
        )
        broad_deck = memory.retrieve_memory_evidence(
            workspace,
            {"sessionKey": short_session_key, "visibleTranscriptLedger": ledger.visible_transcript_deck(workspace, session_key=short_session_key, limit=4)},
            selected_queries=[
                {
                    "queryId": "exact-answer-100-broader-channel",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "me_anna_answer",
                    "targetOffset": 100,
                    "targetSpeaker": "me_anna",
                    "whyNeeded": "current session lacks enough visible answer frames, so retrieval may broaden to the same visible channel",
                }
            ],
            limit=8,
        )
        broad_slices = broad_deck.get("slices") if isinstance(broad_deck.get("slices"), list) else []
        broad_exact = next((item for item in broad_slices if item.get("offsetKind") == "me_anna_answer" and item.get("offsetValue") == 100), {})
        require(broad_exact.get("excerpt") == "ME-ANNA exact answer 6", "exact offset retrieval must broaden to same visible channel when current session is too short", failures)
        require(broad_exact.get("sessionKey") == session_key, "broadened exact offset slice must preserve the source session key", failures)
        base_deck["turnId"] = "turn-current"
        base_deck["prompt"] = "are you the same me-anna as 100 turns ago? what exactly did you say then?"
        base_deck["inventoryId"] = "canonical-test-inventory"
        base_deck["canonicalSelfInventory"] = {
            "inventoryId": "canonical-test-inventory",
            "identityStatement": "ME-ANNA is the same bounded controller-owned self.",
            "authorityLaw": "Controller truth owns identity continuity.",
        }
        base_deck["memoryEvidenceDeck"] = deck
        evidence_plan = {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "exact-answer-100",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "me_anna_answer",
                    "targetOffset": 100,
                    "targetSpeaker": "me_anna",
                    "requiredForCommit": True,
                },
                {
                    "requestId": "exact-turn-100",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "conversation_turn",
                    "targetOffset": 100,
                    "requiredForCommit": True,
                },
            ],
        }
        evidence_deck = engine.resolve_evidence_plan(base_deck, evidence_plan)
        require(not evidence_deck.unresolved_requests, "exact visible-offset evidence requests must resolve from MemoryEvidenceDeck slices", failures)
        exact_facts = [fact for fact in evidence_deck.facts if fact.fact_kind == "visible_transcript_exact_offset"]
        require(any(fact.source_role == "assistant" and "speaker=me_anna;" in fact.text for fact in exact_facts), "ME-ANNA exact-offset facts must carry assistant source role", failures)
        decision = engine.build_exact_offset_memory_backed_main_ctl_decision(base_deck, evidence_deck, deck, {})
        require("operator prompt 6" in decision.get("candidateVisibleAnswer", ""), "exact-offset closure must render paired operator context when conversation_turn evidence exists", failures)
        require("channel=telegram" in decision.get("candidateVisibleAnswer", ""), "exact-offset closure must render source channel provenance", failures)
        require("syntheticOrProbe=false" in decision.get("candidateVisibleAnswer", ""), "exact-offset closure must render synthetic/probe provenance", failures)
        mixed_memory_deck = {
            **deck,
            "slices": [
                exact_answer,
                {
                    "sliceId": "mem-visible-offset-conversation_turn-100-other",
                    "sourceKind": "visible_transcript_exact_offset",
                    "sourceRef": "vf-other",
                    "frameId": "vf-other",
                    "turnId": "different-turn",
                    "sessionKey": "different-session",
                    "speaker": "operator",
                    "messageId": "op-other",
                    "channel": "telegram",
                    "offsetKind": "conversation_turn",
                    "offsetValue": 100,
                    "visibleToOperator": True,
                    "syntheticOrProbe": False,
                    "internalOnly": False,
                    "timestamp": "2026-04-27T00:00:00Z",
                    "excerpt": "unpaired operator context",
                    "truthStatus": "exact_visible_record",
                },
            ],
        }
        mixed_decision = engine.build_exact_offset_memory_backed_main_ctl_decision(base_deck, evidence_deck, mixed_memory_deck, {})
        require("unpaired operator context" not in mixed_decision.get("candidateVisibleAnswer", ""), "exact-offset closure must not label cross-session offset records as paired context", failures)
        require("No paired operator context" in mixed_decision.get("candidateVisibleAnswer", ""), "exact-offset closure must state when no paired context for the exact answer is opened", failures)
        exact_family_decision = engine.build_exact_offset_memory_backed_main_ctl_decision(
            base_deck,
            evidence_deck,
            deck,
            {
                "semanticFamily": "exact_visible_memory_lookup",
                "candidateVisibleAnswer": "Model already found an exact quote, but deterministic closure should still be allowed to preserve provenance.",
                "unresolvedRequiredEvidence": [],
            },
        )
        require(exact_family_decision.get("candidateVisibleAnswer") == decision.get("candidateVisibleAnswer"), "exact visible-memory lookup family must be eligible for deterministic exact-offset closure", failures)
        fresh_interpretation_base_deck = {
            **base_deck,
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "interpretive_self_poetic_followup",
                "interpretationFrameSet": {
                    "frameSetId": "ifs-fresh-current",
                    "frameMode": "fresh_current_interpretation",
                    "selectedFrameId": "self_poetic",
                    "candidates": [{"frameId": "self_poetic", "frameKind": "self_poetic", "selected": True}],
                },
            },
        }
        blocked_exact_decision = engine.build_exact_offset_memory_backed_main_ctl_decision(
            fresh_interpretation_base_deck,
            evidence_deck,
            deck,
            {
                "semanticFamily": "interpretive_completion",
                "interpretationFrameSet": fresh_interpretation_base_deck["turnOrientationFrame"]["interpretationFrameSet"],
                "candidateVisibleAnswer": "",
            },
        )
        require(
            not blocked_exact_decision,
            "fresh/current interpretation frame must not be replaced by deterministic exact-offset recall",
            failures,
        )
        assistant_plan = {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "exact-answer-100-assistant-alias",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "me_anna_answer",
                    "targetOffset": 100,
                    "targetSpeaker": "assistant",
                    "requiredSourceRoles": ["assistant"],
                    "requiredForCommit": True,
                }
            ],
        }
        assistant_alias_deck = engine.resolve_evidence_plan(base_deck, assistant_plan)
        require(not assistant_alias_deck.unresolved_requests, "assistant target speaker must match ME-ANNA exact-offset slices", failures)
        main_speaker_plan = {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "exact-answer-100-main-alias",
                    "allowedSources": ["visible_transcript_ledger_exact_offset"],
                    "offsetKind": "me_anna_answer",
                    "targetOffset": 100,
                    "targetSpeaker": "main",
                    "requiredForCommit": True,
                }
            ],
        }
        main_speaker_deck = engine.resolve_evidence_plan(base_deck, main_speaker_plan)
        require(not main_speaker_deck.unresolved_requests, "main target speaker must match ME-ANNA exact-offset slices as the foreground assistant lane", failures)
        model_supports_alias_decision = engine.normalize_main_ctl_decision(
            {
                "semanticOwner": "main_ctl",
                "semanticFamily": "visible_memory_exact_quote",
                "inventoryId": "canonical-test-inventory",
                "requiredSurfaceClass": "visible_transcript_evidence",
                "requiredSurfaces": ["memory_evidence"],
                "answerClaimLedger": [
                    {
                        "claimId": "claim_exact_quote_100_answer_turns_back",
                        "claimType": "exact_visible_quote",
                        "claimText": "The exact answer is supported by the retrieved exact-offset frame.",
                        "supports": [exact_answer.get("sliceId")],
                        "status": "supported",
                    }
                ],
                "candidateVisibleAnswer": "Interpreting that as my answer from 100 ME-ANNA answer-turns back, the exact visible text was:\n\n\"ME-ANNA exact answer 6\"",
            },
            base_deck=base_deck,
            evidence_deck=evidence_deck,
        )
        alias_validation = engine.validate_decision(
            model_supports_alias_decision,
            evidence_deck,
            prompt_text=base_deck["prompt"],
            selected_evidence_deck={"openedSurfaceIds": ["memory_evidence"]},
        )
        require(
            model_supports_alias_decision.get("answerClaimLedger", [{}])[0].get("supportingFactIds") == [exact_answer.get("sliceId")],
            "model claim support alias 'supports' must normalize to supportingFactIds",
            failures,
        )
        require(alias_validation.get("status") == "PASS", f"exact quote decisions using supports alias must validate; got {alias_validation}", failures)
        model_evidence_alias_decision = engine.normalize_main_ctl_decision(
            {
                "semanticOwner": "main_ctl",
                "semanticFamily": "exact_visible_memory_lookup",
                "inventoryId": "canonical-test-inventory",
                "requiredSurfaceClass": "recent_context",
                "requiredSurfaces": ["memory_evidence"],
                "answerClaimLedger": [
                    {
                        "claim": "The exact answer is supported by the retrieved exact-offset frame.",
                        "evidence": [exact_answer.get("sliceId")],
                        "status": "supported",
                    }
                ],
                "candidateVisibleAnswer": "Interpreting that as my answer from 100 ME-ANNA answer-turns back, the exact visible text was:\n\n\"ME-ANNA exact answer 6\"",
            },
            base_deck=base_deck,
            evidence_deck=evidence_deck,
        )
        evidence_alias_validation = engine.validate_decision(
            model_evidence_alias_decision,
            evidence_deck,
            prompt_text=base_deck["prompt"],
            selected_evidence_deck={"openedSurfaceIds": ["memory_evidence"]},
        )
        require(
            model_evidence_alias_decision.get("answerClaimLedger", [{}])[0].get("supportingFactIds") == [exact_answer.get("sliceId")],
            "model claim support alias 'evidence' must normalize to supportingFactIds",
            failures,
        )
        require(evidence_alias_validation.get("status") == "PASS", f"exact quote decisions using evidence alias must validate; got {evidence_alias_validation}", failures)
        noisy_evidence_deck = engine.EvidenceDeck(
            turn_id=evidence_deck.turn_id,
            base_deck_ref=evidence_deck.base_deck_ref,
            evidence_requests=evidence_deck.evidence_requests,
            facts=evidence_deck.facts,
            excluded_facts=evidence_deck.excluded_facts,
            unresolved_requests=[
                engine.EvidenceRequest(
                    request_id="stale-model-visible-frame-offset",
                    intent="model_overrequested_context",
                    why_needed="not part of exact closure",
                    query="",
                    semantic_query=None,
                    allowed_sources=["visible_transcript_ledger_exact_offset"],
                    required_source_roles=[],
                    excluded_source_roles=[],
                    required_for_commit=True,
                    optional_for_visible_answer=False,
                    offset_kind="visible_frame",
                    target_offset=200,
                    target_speaker="operator",
                )
            ],
        )
        validation = engine.validate_decision(
            decision,
            engine.exact_offset_validation_evidence_deck(noisy_evidence_deck),
            prompt_text=base_deck["prompt"],
        )
        require(validation.get("status") == "PASS", f"exact-offset closure should validate; got {validation}", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL autobiographical_exact_offset_retrieval_selftest\n- " + "\n- ".join(failures))
    print("PASS autobiographical_exact_offset_retrieval_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
