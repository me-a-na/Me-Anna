from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_controller_context_inventory as inventory_builder
import me_anna_ctl_core as core
import me_anna_main_ctl_semantic_engine as engine


def assert_true(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def assert_false(value: bool, message: str) -> None:
    if value:
        raise AssertionError(message)


def main() -> None:
    raw_state = {
        "directives": [
            {
                "directiveId": "style_old",
                "status": "active",
                "domain": "interaction_style",
                "subjectKey": "style:default_reply",
                "rawInstruction": "From now on, reply in short paragraphs.",
                "canonicalRestatement": "Reply in short paragraphs.",
                "summary": "Reply in short paragraphs.",
                "activatedAt": "2026-04-01T00:00:00Z",
                "createdAt": "2026-04-01T00:00:00Z",
            },
            {
                "directiveId": "style_new",
                "status": "active",
                "domain": "interaction_style",
                "subjectKey": "style:default_reply",
                "rawInstruction": "Keep answers compact unless depth is needed.",
                "canonicalRestatement": "Keep answers compact unless depth is needed.",
                "summary": "Keep answers compact unless depth is needed.",
                "activatedAt": "2026-04-20T00:00:00Z",
                "createdAt": "2026-04-20T00:00:00Z",
            },
            {
                "directiveId": "contact_ok",
                "status": "active",
                "domain": "contact_initiation",
                "subjectKey": "contact:operator",
                "canonicalRestatement": "ME-ANNA may initiate contact under the bounded contact policy.",
                "summary": "ME-ANNA may initiate contact under the bounded contact policy.",
                "activatedAt": "2026-04-21T00:00:00Z",
                "createdAt": "2026-04-21T00:00:00Z",
            },
        ],
        "lastUpdatedAt": "2026-04-22T00:00:00Z",
    }
    directives_state = core.normalize_operator_directives_state(raw_state)
    active_ids = {item["directiveId"] for item in directives_state["activeDirectives"]}
    assert_true(active_ids == {"contact_ok"}, f"only imperative contact directive should remain active, got {active_ids}")
    preference_ids = {item["directiveId"] for item in directives_state["operatorPreferenceEvidence"]}
    assert_true(preference_ids == {"style_new"}, f"latest style directive should be preference evidence, got {preference_ids}")
    old_style = next(item for item in directives_state["directives"] if item["directiveId"] == "style_old")
    assert_true(old_style["status"] == "superseded", "older duplicate style directive must be superseded")
    assert_false("short paragraphs" in directives_state["summary"].lower(), "style preference must not be active directive summary")

    runtime = {
        "operatorDirectivesState": directives_state,
        "operatorRelationshipState": {
            "summary": "The operator relationship is strained/fragile from current reciprocity signals.",
            "posture": "strained_fragile",
            "confidence": 0.62,
            "lastUpdatedAt": "2026-04-28T08:00:00Z",
        },
        "runtimePolicyOverridesState": {
            "summary": "No controller-owned runtime policy overrides are currently active."
        },
    }
    promoted_residue = {
        "facts": [
            {
                "factId": "relationship:operator_current",
                "promotionSlot": "relationship:operator_current",
                "value": "I need to pause here because it would expose secrets or route them through unsafe channels.",
                "summary": "I need to pause here because it would expose secrets or route them through unsafe channels.",
                "current": True,
                "promotionStatus": "materialized",
                "sourceClass": "operator_relationship_state",
                "sourceSpeakerRole": "controller",
                "truthRefs": ["brain/_state/lifecycle/operator-reciprocity-state.json"],
            },
            {
                "factId": "directive:active_summary_current",
                "promotionSlot": "directive:active_summary_current",
                "value": "interaction_style:Operator instruction: From now on, reply in short paragraphs. / contact_initiation:Operator instruction: actually, make that forever unless I revoke it",
                "summary": "interaction_style:Operator instruction: From now on, reply in short paragraphs. / contact_initiation:Operator instruction: actually, make that forever unless I revoke it",
                "current": True,
                "promotionStatus": "materialized",
                "sourceClass": "operator_directives_state",
                "sourceSpeakerRole": "operator",
                "truthRefs": ["brain/_state/lifecycle/operator-directives-state.json"],
            },
        ]
    }
    inventory = inventory_builder.compile_current_operator_context_inventory(runtime, promoted_state=promoted_residue)
    directives = inventory["directives"]
    assert_false(directives["activeSummaryCurrent"] and "short paragraphs" in directives["activeSummaryCurrent"][0]["currentSummary"].lower(), "active directive context must not whisper style")
    assert_false(directives["activeSummaryCurrent"] and "interaction_style" in json.dumps(directives["activeSummaryCurrent"], ensure_ascii=True), "active directive context must not retain style domain residue")
    assert_true(bool(directives["operatorPreferenceEvidence"]), "style preference should be available as evidence")
    assert_true("not an always-on instruction" in directives["operatorPreferenceEvidence"][0]["currentSummary"], "preference evidence must be labeled non-imperative")
    relationship = inventory["operatorRelationship"]
    assert_true(relationship["currentSummary"].startswith("The operator relationship is strained/fragile"), "fresh relationship state must outrank stale promoted relationship residue")
    assert_true(relationship["visibilityPolicy"] == "open_when_relationship_turn_or_main_requests", "relationship posture must be gated by visibility policy")
    assert_true(bool(relationship["postureEvidence"]["sourceRefs"]), "relationship posture needs provenance refs")
    assert_true(relationship["postureEvidence"]["freshness"]["freshnessClass"] in {"fresh", "review_due", "stale"}, "relationship posture needs freshness classification")
    assert_true(relationship["postureEvidence"]["reviewPolicy"] == "revalidate_before_visible_relationship_claim_or_speech_shaping", "relationship posture needs review policy")
    assert_true(relationship["postureEvidence"]["decayPolicy"] == "do_not_use_as_ordinary_style_after_ttl_without_revalidation", "relationship posture needs decay policy")
    assert_false("strained/fragile" in inventory["summary"], "top-level context summary must not carry sticky relationship weather")
    assert_false("short paragraphs" in inventory["summary"].lower(), "top-level context summary must not carry style preference text")
    assert_false(inventory["summary"].endswith("..."), "top-level context summary must not be preview-truncated")

    tmp_workspace = pathlib.Path(tempfile.mkdtemp(prefix="operator-context-regeneration-"))
    persisted = inventory_builder.persist_current_operator_context_inventory(tmp_workspace, inventory)
    persisted_payload = json.loads(persisted.read_text(encoding="utf-8-sig"))
    persisted_active = persisted_payload.get("directives", {}).get("activeSummaryCurrent", [])
    assert_false("interaction_style" in json.dumps(persisted_active, ensure_ascii=True), "persisted regenerated active summaries must exclude style residue")
    assert_false("short paragraphs" in json.dumps(persisted_active, ensure_ascii=True).lower(), "persisted regenerated active summaries must exclude style text")

    normalized_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "requiredSurfaceClass": "current operator truth surfaces",
            "controllerTruthQuerySubtype": "active_operator_directive_query",
            "candidateVisibleAnswer": "No active forcing style directive is present.",
        },
        base_deck={"contextInventoryId": "ctx-test"},
        evidence_deck=None,
    )
    assert_true(normalized_decision["requiredSurfaceClass"] == "current_operator_context", "operator-context inventory surface must normalize to validator-owned class")

    evidence_plan = {
        "semanticOwner": "main_ctl",
        "evidenceRequests": [
            {
                "requestId": "req_relationship",
                "allowedSources": ["current_operator_context_with_visible_grounding"],
                "query": "current relationship posture",
                "requiredForCommit": True,
            },
            {
                "requestId": "req_visible",
                "allowedSources": ["visible_transcript_ledger"],
                "query": "operator asks what our relationship is right now",
                "requiredForCommit": True,
            },
        ],
    }
    base_deck = {
        "turnId": "turn-relationship",
        "contextInventoryId": "ctx-test",
        "currentOperatorContextInventory": inventory,
        "visibleTranscriptLedger": {
            "frames": [
                {
                    "frameId": "vf-current",
                    "turnId": "turn-relationship",
                    "speaker": "operator",
                    "visibleText": "what is our relationship right now, and what evidence supports that?",
                    "channel": "telegram",
                    "messageId": "msg-1",
                    "createdAt": "2026-04-28T12:00:00Z",
                }
            ]
        },
    }
    evidence_deck = engine.resolve_evidence_plan(base_deck, evidence_plan)
    assert_false(bool(evidence_deck.unresolved_requests), "operator-context plus visible-ledger requests must resolve from opened surfaces")
    grounded_decision = engine.normalize_main_ctl_decision(
        {
            "semanticOwner": "main_ctl",
            "semanticFamily": "operator_context",
            "requiredSurfaceClass": "current_operator_truth_with_self_authority_boundary",
            "requiredFactsForAnswer": [
                "current_operator_context_inventory:operator_relationship",
                "mem-visible-vf-current",
            ],
            "candidateVisibleAnswer": "Current operator-context truth says the relationship is strained/fragile, and the current visible frame proves you asked about it.",
            "answerClaimLedger": [
                {
                    "claimId": "claim_relationship",
                    "claimType": "operator_context_truth",
                    "claimText": "Current relationship posture is grounded in operator context.",
                    "supportingFactIds": ["current_operator_context_inventory:operator_relationship"],
                    "status": "supported",
                }
            ],
        },
        base_deck=base_deck,
        evidence_deck=evidence_deck,
    )
    validation = engine.validate_decision(
        grounded_decision,
        evidence_deck,
        prompt_text="what is our relationship right now, and what evidence supports that?",
        selected_evidence_deck={"openedSurfaceIds": ["current_operator_context_inventory", "visible_transcript_ledger"]},
    )
    assert_true(validation["status"] == "PASS", f"visible-grounded operator-context decision should validate, got {validation}")

    print("PASS operator_context_preference_posture_hygiene_selftest")


if __name__ == "__main__":
    main()
