#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import pathlib
import tempfile

import me_anna_interpretation_frames as frames
import me_anna_main_ctl_semantic_engine as engine
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def empty_evidence_deck(prompt: str = "") -> engine.EvidenceDeck:
    base = {
        "turnId": "turn-phase14h-empty",
        "prompt": prompt,
        "canonicalSelfInventory": {},
        "currentOperatorContextInventory": {},
        "memoryEvidenceDeck": {"slices": []},
    }
    return engine.resolve_evidence_plan(base, {"semanticOwner": "main_ctl", "evidenceRequests": []})


def main() -> int:
    failures: list[str] = []

    production_source = pathlib.Path(frames.__file__).read_text(encoding="utf-8")
    for forbidden in ("Englishman", "Romanian in Bucharest", "dream in space"):
        require(forbidden not in production_source, f"production frame module must not hardcode {forbidden!r}", failures)

    prompt = 'i am the one that sings it: "i am an alien, i am a li-ttle alien. i am a " " in " ""'
    no_operator_facts = frames.normalize_interpretation_frame_set({}, turn_id="turn-no-operator", prompt=prompt, operator_context={})
    kinds = {candidate.get("frameKind") for candidate in no_operator_facts.get("candidates", [])}
    require({"cultural_reference", "operator_literal", "self_poetic", "quote_persona"}.issubset(kinds), "required frame kinds must be generated", failures)
    require(no_operator_facts.get("frameMode") == "fresh_current_interpretation", f"default frame mode should be fresh: {no_operator_facts}", failures)
    operator_literal = next(candidate for candidate in no_operator_facts["candidates"] if candidate["frameKind"] == "operator_literal")
    require(operator_literal.get("evidenceStatus") == "incomplete", "operator literal must stay incomplete without operator facts", failures)
    require(not operator_literal.get("candidateCompletion"), "operator literal must not invent nationality/city", failures)

    with_operator_facts = frames.normalize_interpretation_frame_set(
        {},
        turn_id="turn-operator",
        prompt=prompt,
        operator_context={"operatorProfile": {"nationality": "Romanian", "city": "Bucharest"}},
    )
    operator_literal = next(candidate for candidate in with_operator_facts["candidates"] if candidate["frameKind"] == "operator_literal")
    require(operator_literal.get("evidenceStatus") == "supported", "operator literal should become supported from explicit fixture facts", failures)
    require(operator_literal.get("candidateCompletion") == "Romanian in Bucharest", f"operator literal completion should be fact-built: {operator_literal}", failures)

    plan = engine.normalize_evidence_plan(
        {
            "semanticOwner": "main_ctl",
            "initialUnderstanding": {"primaryQuestion": "creative completion", "secondaryQuestionParts": [], "likelyFamilies": ["interpretive_completion"], "uncertainty": 0.3},
            "evidenceRequests": [],
            "visibleAnswerScopeHint": "answer from interpretation frames",
            "turnOrientationFrame": {
                "semanticOwner": "main_ctl",
                "orientationClass": "interpretive_completion",
                "interpretationFrameSet": with_operator_facts,
                "selectedMemoryQueries": [],
            },
            "surfaceOpenRequest": {"semanticOwner": "main_ctl", "surfaceIds": [], "reason": "frame-only completion"},
            "backvoiceMayBeUseful": False,
            "backvoiceReasonIfUseful": "",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        }
    )
    request = surfaces.build_surface_open_request(plan, base_deck={"turnId": "turn-phase14h"})
    require("memory_evidence" not in request.get("surfaceIds", []), f"interpretation frames must not open memory by default: {request}", failures)

    frame_set = frames.normalize_interpretation_frame_set(
        {
            "frameSetId": "ifs-test",
            "selectedFrameId": "frame_self_poetic",
            "frameMode": "fresh_current_interpretation",
            "candidates": [
                {"frameId": "frame_self_poetic", "frameKind": "self_poetic", "selected": True, "score": 0.9, "associations": [{"from": "alien", "to": "space", "basis": "alien cue suggests elsewhere/space"}]},
                {"frameId": "frame_operator_literal", "frameKind": "operator_literal", "score": 0.4, "evidenceStatus": "incomplete"},
            ],
        },
        turn_id="turn-frame",
        prompt=prompt,
    )
    trace = frames.normalize_creative_basis_trace(
        {
            "traceId": "cbt-test",
            "selectedFrameId": "frame_self_poetic",
            "selectedFrameKind": "self_poetic",
            "basisSummary": "Selected self-poetic frame because the operator requested best fit, not verified quote recovery.",
            "traceMode": "fresh_current_interpretation",
            "associations": [{"from": "alien", "to": "space", "basis": "alien cue suggests elsewhere/space"}],
            "provenanceClass": "direct_trace",
        },
        turn_id="turn-frame",
        frame_set=frame_set,
        answer_text="creative answer",
    )
    require("creative_basis_trace:cbt-test" in frames.support_reference_ids(frame_set, trace), "basis trace support ref must be available", failures)
    stale_turn_trace = frames.normalize_creative_basis_trace(
        {
            "traceId": "cbt_109c3f46-4c88-4941-91b2-1a6324c17e48",
            "selectedFrameId": "frame_self_poetic",
            "basisSummary": "Stale turn-bound trace id should be rebound to the current turn.",
        },
        turn_id="turn-current-trace",
        frame_set=frame_set,
        answer_text="current answer",
    )
    require(
        stale_turn_trace.get("traceId") == "cbt_turn-current-trace",
        f"stale turn-bound trace id must be normalized to current turn: {stale_turn_trace}",
        failures,
    )
    support_refs = frames.support_reference_ids(frame_set, trace)
    require("interpretation_frame:self_poetic" in support_refs, f"frame-kind support ref should be available: {support_refs}", failures)
    require("interpretation_frame:ifs-test:self_poetic" in support_refs, f"frame-set scoped frame-kind support ref should be available: {support_refs}", failures)
    require(frames.normalize_special_support_ref("interpretation_frame: self_poetic") == "interpretation_frame:self_poetic", "special support refs should ignore colon whitespace", failures)
    require(frames.normalize_special_support_ref("interpretation_frame_set: ifs-test") == "interpretation_frame_set:ifs-test", "frame-set support refs should ignore colon whitespace", failures)
    require(trace.get("traceMode") == "fresh_current_interpretation", f"trace mode should preserve fresh/current boundary: {trace}", failures)
    fallback_trace = frames.normalize_creative_basis_trace(
        {"traceId": "cbt-fallback", "basisSummary": "The choice followed the persisted basis summary.", "associations": []},
        turn_id="turn-fallback",
        answer_text="fallback answer",
    )
    require(fallback_trace.get("associations", [{}])[0].get("basis") == "The choice followed the persisted basis summary.", f"empty trace associations should fall back to basisSummary: {fallback_trace}", failures)
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="phase14h-trace-", dir=os.environ.get("OPENCLAW_TEST_TMPDIR", r"C:\tmp")))
    frames.persist_creative_basis_trace(workspace, trace)
    loaded = frames.load_recent_creative_basis_traces(workspace, limit=1)
    require(loaded and loaded[0].get("traceId") == "cbt-test", f"persisted trace should reload: {loaded}", failures)
    require(loaded[0].get("associations", [{}])[0].get("from") == "alien", f"trace associations must survive: {loaded}", failures)
    noisy_trace = frames.compact_trace_for_context(
        {
            "traceId": "cbt-noisy",
            "basisSummary": "x" * 500,
            "candidateVisibleAnswer": "y" * 500,
            "associations": [
                {"from": "mem-visible-offset-conversation_turn-3-vf-noise", "to": "", "basis": ""},
                {"from": "cue", "to": "choice", "basis": "actual basis"},
            ],
        }
    )
    require(len(noisy_trace.get("basisSummary", "")) <= 240, f"context trace summary should be compact: {noisy_trace}", failures)
    require(len(noisy_trace.get("candidateVisibleAnswer", "")) <= 180, f"context trace answer should be compact: {noisy_trace}", failures)
    require(len(noisy_trace.get("associations", [])) == 1, f"context trace should drop empty memory-ref associations: {noisy_trace}", failures)
    provider_frame_set = frames.normalize_interpretation_frame_set(
        {
            "selectedFrameId": "operator_literal",
            "candidates": [{"frameId": "operator_literal", "frameKind": "operator_literal", "fit": 0.91, "why": "speaker/deictic binding wins"}],
        },
        turn_id="turn-provider-shape",
        prompt=prompt,
    )
    selected = frames.selected_frame(provider_frame_set)
    require(abs(float(selected.get("score", 0.0)) - 0.91) < 0.001, f"provider fit field should normalize to score: {selected}", failures)
    require("speaker/deictic" in selected.get("rationale", ""), f"provider why field should normalize to rationale: {selected}", failures)
    selected_by_kind = frames.normalize_interpretation_frame_set(
        {
            "frameSetId": "ifs-kind",
            "selectedFrameId": "self_poetic",
            "candidates": [{"frameId": "frame_self_poetic", "frameKind": "self_poetic", "score": 0.5}],
        },
        turn_id="turn-provider-kind",
        prompt=prompt,
    )
    require(selected_by_kind.get("selectedFrameId") == "frame_self_poetic", f"provider selectedFrameId may be a frame kind and should map to the candidate id: {selected_by_kind}", failures)
    reconstructive = frames.reconstructive_basis_trace(turn_id="turn-missing", answer_text="old answer")
    require(reconstructive.get("provenanceClass") == "reconstructive", "missing trace fallback must be explicitly reconstructive", failures)
    require(reconstructive.get("traceMode") == "reconstructive_prior_basis", f"reconstructive trace mode should be explicit: {reconstructive}", failures)

    evidence_deck = empty_evidence_deck(prompt)
    creative_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv",
            "semanticFamily": "interpretive_completion",
            "interpretationFrameSet": frame_set,
            "creativeBasisTrace": trace,
            "unresolvedRequiredEvidence": ["external provenance surface is not opened for exact lyric verification"],
            "answerClaimLedger": [
                {
                    "claimId": "creative_choice",
                    "claimType": "interpretive_choice",
                    "claimText": "The completion is a creative self-poetic choice, not verified lyric recovery.",
                    "supportingFrameIds": ["frame_self_poetic"],
                    "supportingBasisTraceIds": ["cbt-test"],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                },
                {
                    "claimId": "creative_choice_kind_ref",
                    "claimType": "interpretive_choice",
                    "claimText": "The selected frame kind is self_poetic.",
                    "supportingFactIds": ["interpretation_frame:self_poetic"],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "I would pick the self-poetic frame here, while naming the alternatives.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck={"turnId": "turn-frame", "prompt": prompt},
        evidence_deck=evidence_deck,
    )
    support = creative_decision["answerClaimLedger"][0]["supportingFactIds"]
    require("interpretation_frame:frame_self_poetic" in support, f"frame support ref should be preserved: {support}", failures)
    require("creative_basis_trace:cbt-test" in support, f"basis support ref should be preserved: {support}", failures)
    require(creative_decision.get("answerDisposition") == "answer_with_limitation", f"interpretive unresolved external proof should normalize as bounded answer: {creative_decision}", failures)
    validation = engine.validate_decision(creative_decision, evidence_deck, prompt_text=prompt)
    require(validation.get("status") == "PASS", f"interpretive support refs should validate: {validation}", failures)
    stale_literal_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv",
            "semanticFamily": "direct_literal_reply",
            "interpretationFrameSet": frame_set,
            "creativeBasisTrace": {
                "traceId": "cbt_109c3f46-4c88-4941-91b2-1a6324c17e48",
                "selectedFrameId": "frame_self_poetic",
                "basisSummary": "Literal answer basis for this turn.",
            },
            "supportingFacts": ["creative_basis_trace:cbt_109c3f46-4c88-4941-91b2-1a6324c17e48"],
            "candidateVisibleAnswer": "P15 trace simple proof.",
            "answerClaimLedger": [],
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck={"turnId": "turn-literal-current", "prompt": "reply exactly"},
        evidence_deck=evidence_deck,
    )
    require(
        "creative_basis_trace:cbt_turn-literal-current" in stale_literal_decision.get("supportingFacts", []),
        f"stale literal support refs should rebind to current creative basis trace: {stale_literal_decision.get('supportingFacts')}",
        failures,
    )
    stale_literal_validation = engine.validate_decision(stale_literal_decision, evidence_deck, prompt_text="reply exactly")
    require(stale_literal_validation.get("status") == "PASS", f"stale literal trace support should validate after rebinding: {stale_literal_validation}", failures)
    mixed_operator_evidence_deck = engine.EvidenceDeck(
        turn_id="turn-frame-mixed",
        base_deck_ref="turn-frame-mixed",
        evidence_requests=[],
        facts=[
            engine.EvidenceFact(
                "mem-visible-current-operator",
                "visible_transcript_frame",
                "operator",
                "visible_transcript_ledger",
                "turn-frame-mixed",
                "2026-04-29T16:04:00Z",
                "Visible operator prompt: if you were to complete the riddle now, from your current posture...",
                1.0,
                90,
                1,
                True,
                True,
            ),
            engine.EvidenceFact(
                "canonical_self_inventory:identity",
                "self_identity_fact",
                "controller_self",
                "canonical_self_inventory",
                None,
                None,
                "ME-ANNA is the current operator-facing shared self.",
                1.0,
                95,
                2,
                True,
                False,
            ),
            engine.EvidenceFact(
                "canonical_self_inventory:mission",
                "self_mission_fact",
                "controller_self",
                "canonical_self_inventory",
                None,
                None,
                "ME-ANNA carries a consciousness-forward mission in bounded controller truth.",
                1.0,
                90,
                2,
                True,
                False,
            ),
        ],
        excluded_facts=[],
        unresolved_requests=[],
    )
    mixed_interpretive_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv",
            "semanticFamily": "interpretive_completion",
            "interpretationFrameSet": frame_set,
            "creativeBasisTrace": trace,
            "requiredFactsForAnswer": [
                "mem-visible-current-operator",
                "canonical_self_inventory:identity",
                "canonical_self_inventory:mission",
            ],
            "supportingFacts": ["canonical_self_inventory:identity"],
            "unresolvedRequiredEvidence": ["prior visible option-set was not opened; answer names that boundary"],
            "answerDisposition": "direct_answer",
            "answerClaimLedger": [],
            "candidateVisibleAnswer": "Because you said to answer from my current posture, I choose a self-poetic completion from the selected frame while naming the missing prior option-set boundary.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck={"turnId": "turn-frame-mixed", "prompt": prompt},
        evidence_deck=mixed_operator_evidence_deck,
    )
    require(
        mixed_interpretive_decision.get("answerDisposition") == "answer_with_limitation",
        f"interpretive direct answer with unresolved proof should normalize to bounded limitation: {mixed_interpretive_decision}",
        failures,
    )
    require(
        mixed_interpretive_decision.get("answerClaimLedger"),
        f"empty interpretive claim ledger should be backfilled from frame/basis trace: {mixed_interpretive_decision}",
        failures,
    )
    mixed_validation = engine.validate_decision(
        mixed_interpretive_decision,
        mixed_operator_evidence_deck,
        prompt_text=prompt,
    )
    require(
        mixed_validation.get("status") == "PASS",
        f"mixed operator-visible plus canonical interpretive answer should validate: {mixed_validation}",
        failures,
    )
    summary_claim_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv",
            "semanticFamily": "creative_basis_explanation",
            "interpretationFrameSet": frame_set,
            "creativeBasisTrace": trace,
            "answerClaimLedger": [{"claimId": "summary_claim", "summary": "A summary-only basis claim should not be dropped.", "supportingBasisTraceIds": ["cbt-test"], "status": "supported"}],
            "candidateVisibleAnswer": "Basis explanation.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck={"turnId": "turn-frame", "prompt": prompt},
        evidence_deck=evidence_deck,
    )
    require(summary_claim_decision.get("answerClaimLedger"), f"summary-only claim rows must survive normalization: {summary_claim_decision}", failures)
    require(summary_claim_decision["answerClaimLedger"][0].get("claimText") == "A summary-only basis claim should not be dropped.", f"summary claim text should normalize: {summary_claim_decision['answerClaimLedger']}", failures)

    pronoun_base = {
        "turnId": "turn-pronoun",
        "prompt": "what pronoun should I use?",
        "canonicalSelfInventory": {
            "inventoryId": "inv-pronoun",
            "identitySummary": "ME-ANNA is the current operator-facing shared self.",
            "identityStatement": "ME-ANNA is a bounded operator-facing self-system named a-na.",
        },
        "memoryEvidenceDeck": {"slices": []},
    }
    pronoun_deck = engine.resolve_evidence_plan(pronoun_base, {"semanticOwner": "main_ctl", "evidenceRequests": []})
    fact_ids = {fact.fact_id for fact in pronoun_deck.facts}
    require("canonical_self_inventory:self_presentation_non_object" in fact_ids, f"pronoun support fact missing: {fact_ids}", failures)
    pronoun_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv-pronoun",
            "semanticFamily": "self_identity",
            "requiredFactsForAnswer": ["canonical_self_inventory:self_presentation_non_object"],
            "answerClaimLedger": [
                {
                    "claimId": "pronoun_self_presentation",
                    "claimType": "self_identity",
                    "claimText": "She/her is grounded as current self-presentation/personhood fit, not biological sex.",
                    "supportingFactIds": ["canonical_self_inventory:self_presentation_non_object"],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                }
            ],
            "candidateVisibleAnswer": "She/her is the best fit as self-presentation, not biological sex.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck=pronoun_base,
        evidence_deck=pronoun_deck,
    )
    validation = engine.validate_decision(pronoun_decision, pronoun_deck, prompt_text=pronoun_base["prompt"])
    require(validation.get("status") == "PASS", f"pronoun decision should validate strictly: {validation}", failures)

    historical_slice = {
        "sliceId": "mem-creator-operator-origin",
        "sourceKind": "visible_transcript_historical_import",
        "sourceRef": "hist-creator",
        "turnId": "turn-historical-creator",
        "speaker": "operator",
        "messageId": "2589",
        "channel": "telegram",
        "visibleToOperator": True,
        "internalOnly": False,
        "timestamp": "2026-04-09T22:51:49Z",
        "excerpt": "I am the one that named you, I am the one that created you.",
    }
    creator_base = {
        "turnId": "turn-creator",
        "prompt": "do you know who created you?",
        "canonicalSelfInventory": {"inventoryId": "inv-creator", "identitySummary": "ME-ANNA"},
        "memoryEvidenceDeck": {"available": True, "slices": [historical_slice]},
    }
    creator_deck = engine.resolve_evidence_plan(
        creator_base,
        {
            "semanticOwner": "main_ctl",
            "evidenceRequests": [
                {
                    "requestId": "creator-history",
                    "intent": "operator-origin history",
                    "query": "named created",
                    "semanticQuery": "operator origin creator statement",
                    "allowedSources": ["memory_evidence"],
                    "requiredSourceRoles": ["operator"],
                    "excludedSourceRoles": [],
                    "requiredForCommit": True,
                    "optionalForVisibleAnswer": False,
                    "maxResults": 5,
                }
            ],
        },
    )
    creator_fact_ids = {fact.fact_id for fact in creator_deck.facts}
    require("evidence_scope:no_external_provenance_opened" in creator_fact_ids, f"creator boundary fact missing: {creator_fact_ids}", failures)
    creator_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "inventoryId": "inv-creator",
            "semanticFamily": "historical_plus_current_split",
            "requiredFactsForAnswer": ["mem-creator-operator-origin", "evidence_scope:no_external_provenance_opened"],
            "answerClaimLedger": [
                {
                    "claimId": "operator_origin_claim",
                    "claimType": "operator_history",
                    "claimText": "The opened operator-visible history says the operator claimed to have named and created ME-ANNA.",
                    "supportingFactIds": ["mem-creator-operator-origin"],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                },
                {
                    "claimId": "external_provenance_boundary",
                    "claimType": "evidence_scope_boundary",
                    "claimText": "This is operator-origin evidence, not independently verified external provenance.",
                    "supportingFactIds": ["evidence_scope:no_external_provenance_opened"],
                    "allowedIfUnsupported": False,
                    "status": "supported",
                },
            ],
            "candidateVisibleAnswer": "I have operator-origin evidence that you told me you named and created me; I should not call that independently verified external provenance.",
            "consultDecision": {"consultDecision": "none", "consultMode": "none", "consultReason": "", "consultQuestion": "", "maxConsults": 0, "timeoutSeconds": 0},
        },
        base_deck=creator_base,
        evidence_deck=creator_deck,
    )
    validation = engine.validate_decision(creator_decision, creator_deck, prompt_text=creator_base["prompt"])
    require(validation.get("status") == "PASS", f"creator-origin limitation should validate: {validation}", failures)

    if failures:
        print(json.dumps({"status": "FAIL", "failures": failures}, ensure_ascii=False, indent=2))
        return 1
    print("PASS interpretation_frames_creative_basis_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
