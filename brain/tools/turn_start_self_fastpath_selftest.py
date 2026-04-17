from __future__ import annotations

import json
import pathlib
import sqlite3
import tempfile

import codex_direct_turn_semantic_judge
import me_anna_ctl_core
import me_anna_recall_family
import me_anna_self_unification


def function_source(source_text: str, function_name: str) -> str:
    marker = f"def {function_name}("
    _, _, tail = source_text.partition(marker)
    assert tail, f"missing function source for {function_name}"
    body, _, _ = tail.partition("\ndef ")
    return marker + body


def main() -> None:
    source_text = pathlib.Path(me_anna_ctl_core.__file__).read_text(encoding="utf-8")
    assert "def persist_canonical_turn_state_bundle(" in source_text
    assert source_text.count("persist_canonical_turn_state_bundle(") >= 2
    assert '"nonCanonicalReplay": True' in source_text
    assert '"canonicalTurnStateWritten": False' in source_text
    direct_reply_source = function_source(source_text, "build_controller_direct_self_reply")
    assert "normalize_visible_reply_text(" in direct_reply_source
    assert "normalize_preview(direct_text" not in direct_reply_source
    due_task_notice_source = function_source(source_text, "emit_due_task_clarification_notice")
    assert "message = normalize_visible_reply_text(" in due_task_notice_source
    assert "message = normalize_preview(" not in due_task_notice_source
    owner_lease_notice_source = function_source(source_text, "send_owner_lease_operator_notice")
    assert "message = normalize_visible_reply_text(" in owner_lease_notice_source
    assert "message = normalize_preview(" not in owner_lease_notice_source

    meta = me_anna_ctl_core.extract_wrapped_telegram_message_metadata(
        'Conversation info (untrusted metadata):\n```json\n{"message_id":"2614","sender_id":"685428367","timestamp":"Fri 2026-04-10 18:19 GMT+3"}\n```\n\nwho are you?'
    )
    assert meta["messageId"] == "2614"
    assert meta["senderId"] == "685428367"
    assert me_anna_ctl_core.is_direct_telegram_operator_session("agent:main:telegram:direct:685428367")
    assert me_anna_ctl_core.prompt_requests_long_form_self_answer("who are you in detail?")
    assert not me_anna_ctl_core.prompt_requests_long_form_self_answer("who are you?")
    assert me_anna_ctl_core.prompt_is_main_direct_advisory_plan_question(
        "what's next for your mission, what do you suggest we fix/upgrade for you?"
    )
    assert me_anna_ctl_core.prompt_is_main_direct_provenance_audit_question(
        "did you scrap info for this, or did you check the actual implementation?"
    )
    assert me_anna_ctl_core.prompt_is_name_meaning_memory_question(
        "do you remember what I told you your name means?"
    )
    assert not me_anna_ctl_core.prompt_is_name_meaning_memory_question(
        "do you know what your name means? what me-anna means?"
    )
    assert me_anna_ctl_core.prompt_is_plain_self_topology_turn("what is your topology?")
    assert me_anna_ctl_core.prompt_is_plain_self_update_turn("what is your current self update?")
    assert not me_anna_self_unification.strong_explicit_direct_turn_target_for_shadow(
        {
            "interpretationClass": "advisory_plan",
            "mainDirectTurnClass": "advisory_plan",
            "controllerTruthFamilyClass": "",
            "selfAnswerSurfaceClass": "none",
            "activeReferentId": "",
            "activeReferentKind": "",
            "clearWinner": True,
            "needsClarification": False,
            "fallbackUsed": False,
        }
    )
    assert me_anna_self_unification.strong_explicit_direct_turn_target_for_shadow(
        {
            "interpretationClass": "self_update",
            "mainDirectTurnClass": "self_update",
            "controllerTruthFamilyClass": "self_update",
            "selfAnswerSurfaceClass": "current_self_update",
            "activeReferentId": "self_update_current",
            "activeReferentKind": "self_state",
            "clearWinner": True,
            "needsClarification": False,
            "fallbackUsed": False,
        }
    )
    assert me_anna_ctl_core.local_consult_class_is_controller_truth_self({"consult_class": "self_identity"})
    assert me_anna_ctl_core.local_consult_class_is_controller_truth_self({"consult_class": "meaning_reflection"})
    assert me_anna_ctl_core.local_consult_class_is_controller_truth_self({"consult_class": "uncertainty_reflection"})
    assert me_anna_ctl_core.local_consult_class_is_controller_truth_self({"consult_class": "relationship_policy"})

    temporal_fastpath = me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
        "do you know what temporal is currently doing for you?",
        runtime={},
        local_consult_parse={},
    )
    assert temporal_fastpath["consult_class"] == "self_identity"
    assert temporal_fastpath["anchor_text_or_none"] == "self_runtime"
    assert temporal_fastpath["consult_target"] == "controller_truth"

    assert (
        me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
            "what's next for your mission, what do you suggest we fix/upgrade for you?",
            runtime={},
            local_consult_parse={},
        )
        == {}
    )
    assert (
        me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
            "did you scrap info for this, or did you check the actual implementation?",
            runtime={},
            local_consult_parse={},
        )
        == {}
    )
    assert (
        me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
            "do you remember what I told you your name means?",
            runtime={},
            local_consult_parse={},
        )
        == {}
    )

    topology_fastpath = me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
        "what is your topology?",
        runtime={},
        local_consult_parse={},
    )
    assert topology_fastpath["consult_class"] == "self_identity"
    assert topology_fastpath["anchor_text_or_none"] == "self_topology"
    assert topology_fastpath["consult_target"] == "controller_truth"

    mission_fastpath = me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
        "what is your mission?",
        runtime={},
        local_consult_parse={"consult_class": "meaning_reflection", "confidence": 0.74, "rationale_short": "mission"},
    )
    assert mission_fastpath["consult_class"] == "meaning_reflection"
    assert mission_fastpath["consult_target"] == "controller_truth"

    route = me_anna_ctl_core.build_local_controller_truth_route_result(
        prompt="who are you?",
        session_key="agent:main:telegram:direct:685428367",
        agent_id="main",
        turn_mode="interactive_execute",
        consult_parse={"consult_class": "self_identity", "confidence": 0.98, "rationale_short": "identity"},
    )
    assert route["rolloutMode"] == "cutover"
    assert route["backvoiceRequirement"]["required"] is False
    assert route["fastpathUsed"] is True
    assert route["parserProvenance"] == "controller_local_fastpath"
    assert route["routeFrame"].primary_family == "awareness_self"

    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_self_identity") == "self_identity"
    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_self_runtime") == "self_runtime"
    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_self_topology") == "self_topology"
    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_mission_posture") == "mission_posture"
    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_uncertainty_posture") == "uncertainty_posture"
    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_operator_relationship") == "operator_relationship"
    assert me_anna_ctl_core.controller_truth_family_class_from_surface("current_self_update") == "self_update"
    assert me_anna_ctl_core.direct_self_truth_fastpath_class("self_runtime") == "direct_self_truth:self_runtime"

    direct_text, direct_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_self_identity",
            "selfAnswerSurfaceId": "me_anna_identity_current",
            "selfAnswerSurfaceSummary": "ME-ANNA is a bounded operator-facing self-system.",
            "organismIdentityState": {"selfHandle": "a-na"},
            "preferredCurrentSelfIdentityAnswer": {
                "summary": "ME-ANNA is a bounded operator-facing self-system."
            },
        },
        "who are you?",
    )
    assert direct_text.startswith("I am ")
    assert direct_surface["surfaceClass"] == "current_self_identity"
    name_meaning_text, name_meaning_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_self_identity",
            "selfAnswerSurfaceId": "me_anna_identity_current",
            "selfAnswerSurfaceSummary": "ME-ANNA is a bounded operator-facing self-system.",
            "organismIdentityState": {"selfHandle": "a-na"},
            "preferredCurrentSelfIdentityAnswer": {
                "summary": "ME-ANNA is a bounded operator-facing self-system."
            },
        },
        "do you know what your name means? what me-anna means?",
    )
    assert name_meaning_surface["surfaceClass"] == "current_self_identity"
    assert "constructed identity-name" in name_meaning_text
    assert "a-na" in name_meaning_text.lower()
    assert "ME points to the present self" in name_meaning_text

    runtime_direct_text, runtime_direct_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_self_runtime",
            "selfAnswerSurfaceId": "temporal_orchestration",
            "selfAnswerSurfaceSummary": "Temporal runtime reached 127.0.0.1:9233 in namespace default.",
            "preferredCurrentSelfRuntimeAnswer": {
                "summary": "Temporal runtime reached 127.0.0.1:9233 in namespace default.",
                "factSummary": "Temporal runtime reached 127.0.0.1:9233 in namespace default.",
            },
        },
        "do you know what temporal is currently doing for you?",
        consult_class_override="self_runtime",
    )
    assert runtime_direct_text.startswith("Yes. ")
    assert runtime_direct_surface["surfaceClass"] == "current_self_runtime"
    relationship_direct_text, relationship_direct_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_operator_relationship",
            "selfAnswerSurfaceId": "operator_relationship_current",
            "selfAnswerSurfaceSummary": "Disagreement resolution is fragile with the clearest signal in 7d. / question cadence x0.80 / challenge cadence x0.85.",
            "operatorRelationshipState": {
                "posture": "repairing",
                "summary": "Disagreement resolution is fragile with the clearest signal in 7d. / question cadence x0.80 / challenge cadence x0.85.",
            },
            "preferredCurrentOperatorRelationshipAnswer": {
                "summary": "Disagreement resolution is fragile with the clearest signal in 7d. / question cadence x0.80 / challenge cadence x0.85.",
                "factValueSummary": "question cadence x0.80 / challenge cadence x0.85 / check-in cadence x0.82",
            },
        },
        "what are we to each other?",
        consult_class_override="operator_relationship",
    )
    assert relationship_direct_surface["surfaceClass"] == "current_operator_relationship"
    assert "question cadence" not in relationship_direct_text.lower()
    assert relationship_direct_text.startswith("We are in a repairing operator relationship")
    organ_direct_text, organ_direct_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_self_topology",
            "selfAnswerSurfaceId": "organ_role_map_overview",
            "selfAnswerSurfaceSummary": "Controller-owned doctrine seed for ME-ANNA identity, organ-role answers, and same-self continuity.",
            "organAttentionProfile": {
                "items": [
                    {"organId": "main_lane", "name": "Main Lane", "organClass": "cognitive_lane", "role": "Primary execution authority for operator-facing work."},
                    {"organId": "codex_backvoice", "name": "Codex Backvoice", "organClass": "reflective_lane", "role": "Primary reflective advisory lane."},
                    {"organId": "self_model", "name": "Self Model", "organClass": "identity_core", "role": "Identity organ."},
                    {"organId": "gateway_body", "name": "Gateway Body", "organClass": "runtime_body", "role": "Live OpenClaw body hosting main."},
                ]
            },
        },
        "what organs do you have?",
        consult_class_override="self_identity",
    )
    assert organ_direct_surface["surfaceClass"] == "current_self_topology"
    assert organ_direct_text.startswith("I have several same-self different-function organs")
    assert "Controller-owned doctrine seed" not in organ_direct_text
    assert "..." not in organ_direct_text
    eleven_d_direct_value = (
        "Whole-ledger 11D census found 1 latest-open canonical groups across 332 canonical groups and 5419 ledger rows. "
        "The active floor remains route misclassification repair, and the latest open group still carries its full canonical prompt identity."
    )
    eleven_d_direct_text, eleven_d_direct_surface = me_anna_ctl_core.build_controller_direct_self_reply(
        {
            "selfAnswerSurfaceClass": "current_self_runtime",
            "selfAnswerSurfaceId": "11d_learning",
            "selfAnswerSurfaceSummary": "11D current runtime summary.",
            "preferredCurrentSelfRuntimeAnswer": {
                "summary": "11D current runtime summary.",
                "factSummary": "11D current runtime summary.",
                "factValueSummary": eleven_d_direct_value,
            },
        },
        "and what is 11d currently doing for you?",
        consult_class_override="self_runtime",
    )
    assert eleven_d_direct_surface["surfaceClass"] == "current_self_runtime"
    assert eleven_d_direct_text == eleven_d_direct_value
    assert "..." not in eleven_d_direct_text
    long_clarification = (
        "Please clarify which same-self organ you mean: Main Lane, Codex Backvoice, OpenClaw Backvoice, Continuity Spine, "
        "Self Model, Awareness Router, Subjective State Model, Architect Mind, Commitment Graph, Memory Spine, Idle Cognition, "
        "Dream Cognition, Curiosity Cognition, 11D Learning, Operator Reciprocity, Gateway Body, Controller Daemon, Temporal Runtime, or Temporal Worker?"
    )
    long_clarification_interpretation = me_anna_ctl_core.normalize_direct_turn_interpretation_payload(
        {
            "interpretation_class": "needs_clarification",
            "needs_clarification": True,
            "clarification_question": long_clarification,
        },
        raw_utterance="what are these?",
    )
    assert me_anna_ctl_core.direct_turn_interpretation_reply_only_notice(long_clarification_interpretation) == me_anna_ctl_core.normalize_visible_reply_text(long_clarification)
    assert "..." not in me_anna_ctl_core.direct_turn_interpretation_reply_only_notice(long_clarification_interpretation)
    organ_runtime = me_anna_ctl_core.apply_turn_answer_object_runtime_state(
        {
            "selfAnswerSurfaceClass": "current_self_topology",
            "selfAnswerSurfaceId": "organ_role_map_overview",
            "selfAnswerSurfaceSummary": "Controller-owned doctrine seed for ME-ANNA identity, organ-role answers, and same-self continuity.",
            "organAttentionProfile": {
                "items": [
                    {"organId": "main_lane", "name": "Main Lane", "organClass": "cognitive_lane", "role": "Primary execution authority for operator-facing work."},
                    {"organId": "self_model", "name": "Self Model", "organClass": "identity_core", "role": "Identity organ."},
                    {"organId": "gateway_body", "name": "Gateway Body", "organClass": "runtime_body", "role": "Live OpenClaw body hosting main."},
                ]
            },
        },
        prompt="what organs do you have?",
        turn_id="turn-organs",
        session_key="agent:main:telegram:direct:685428367",
    )
    assert organ_runtime["answerObjectClass"] == "organ_overview"
    demonstrative_followup = me_anna_ctl_core.build_answer_object_followup_reply(organ_runtime, "what are these?")
    assert demonstrative_followup.startswith("They are same-self different-function organs")
    provenance_followup = me_anna_ctl_core.build_answer_object_followup_reply(organ_runtime, "but where did you come up with them?")
    assert "controller-owned topology and self-model surfaces" in provenance_followup
    relationship_runtime = me_anna_ctl_core.apply_turn_answer_object_runtime_state(
        {
            "selfAnswerSurfaceClass": "current_operator_relationship",
            "selfAnswerSurfaceId": "operator_relationship_current",
            "operatorRelationshipState": {
                "available": True,
                "posture": "strained",
                "summary": "Relationship posture is strained and needs careful bounded repair.",
                "activeIncident": {"summary": "Recent reciprocity and repair quality indicate strain that still needs bounded repair."},
                "persistenceSummary": "Repair followthrough is fragile with the clearest signal in 7d.",
                "scheduleSummary": "question cadence x0.80 / challenge cadence x0.85 / check-in cadence x0.82",
            },
        },
        prompt="what are we to each other?",
        turn_id="turn-relationship",
        session_key="agent:main:telegram:direct:685428367",
    )
    relationship_followup = me_anna_ctl_core.build_answer_object_followup_reply(
        relationship_runtime,
        "and why would you say trust and repair are fragile? what do you feel regarding this?",
    )
    assert "controller-owned relationship state" in relationship_followup
    assert "not human emotion" in relationship_followup
    assert "..." not in relationship_followup

    controller_runtime_result = me_anna_ctl_core.normalize_controller_truth_fastpath_contract(
        {
            "ordinaryTurnConsultTarget": "controller_truth",
            "ordinaryTurnConsultDecisionSource": "direct_controller_truth",
            "selfAnswerSurfaceClass": "current_self_runtime",
            "fastpathClass": "ordinary_consult:self_identity",
        },
        {
            "selfAnswerSurfaceClass": "current_self_runtime",
        },
    )
    assert controller_runtime_result["controllerTruthFamilyClass"] == "self_runtime"
    assert controller_runtime_result["fastpathClass"] == "direct_self_truth:self_runtime"

    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "who are you?",
            session_key="agent:main:telegram:direct:685428367",
            direct_self_truth_short=True,
        )
        == "self_truth_short"
    )
    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "do you know what temporal is currently doing for you? explain in detail.",
            session_key="agent:main:telegram:direct:685428367",
            detailed_self_truth=True,
        )
        == "self_truth_detailed"
    )
    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "what's next for your mission, what do you suggest we fix/upgrade for you?",
            session_key="agent:main:telegram:direct:685428367",
        )
        == "advisory_plan"
    )
    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "did you scrap info for this, or did you check the actual implementation?",
            session_key="agent:main:telegram:direct:685428367",
        )
        == "provenance_audit"
    )
    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "do you remember what I told you your name means?",
            session_key="agent:main:telegram:direct:685428367",
            direct_self_truth_short=True,
        )
        == "ordinary_execute"
    )
    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "who are you?",
            session_key="agent:main:webchat:direct:123",
            direct_self_truth_short=True,
        )
        == "ordinary_execute"
    )
    validated_name_meaning = me_anna_ctl_core.apply_explicit_direct_turn_interpretation_validator(
        "do you remember what I told you your name means?",
        {
            "raw_utterance": "do you remember what I told you your name means?",
            "source_surface": "telegram",
        },
        {
            "interpretationClass": "needs_clarification",
            "needsClarification": True,
            "clarificationQuestion": "clarify",
        },
    )
    assert validated_name_meaning["interpretationClass"] == "needs_clarification"
    validated_runtime = me_anna_ctl_core.apply_explicit_direct_turn_interpretation_validator(
        "do you know what temporal is currently doing for you?",
        {
            "raw_utterance": "do you know what temporal is currently doing for you?",
            "source_surface": "telegram",
        },
        {
            "interpretationClass": "needs_clarification",
            "needsClarification": True,
            "clarificationQuestion": "clarify",
        },
    )
    assert validated_runtime["interpretationClass"] == "self_runtime"
    broad_temporal_current = me_anna_ctl_core.apply_explicit_direct_turn_interpretation_validator(
        "what ca you tell me about temporal?",
        {
            "raw_utterance": "what ca you tell me about temporal?",
            "source_surface": "telegram",
        },
        {
            "interpretationClass": "self_topology",
            "confidence": 0.88,
            "winnerMargin": 0.46,
            "supportEvidence": [{"text": "tell me about temporal?", "start": 12, "end": 35}],
        },
    )
    assert broad_temporal_current["interpretationClass"] == "self_topology"
    guarded_temporal_floor = me_anna_ctl_core.apply_direct_turn_temporal_guardrail(
        "what ca you tell me about temporal?",
        {
            "raw_utterance": "what ca you tell me about temporal?",
            "source_surface": "telegram",
        },
        {
            "interpretationClass": "ordinary_execute",
            "confidence": 0.51,
            "winnerMargin": 0.08,
        },
    )
    assert guarded_temporal_floor["interpretationClass"] == "needs_clarification"
    preserved_durable_runtime = me_anna_ctl_core.preserve_direct_turn_interpretation_runtime_state(
        {
            "selfDoctrineRegistry": me_anna_ctl_core.default_self_doctrine_registry(),
            "turnSelfPacket": {"turnId": "turn-durable", "promptPreview": "do you remember what I told you your name means?"},
        },
        {
            "interpretationClass": "durable_semantic",
            "mainDirectTurnClass": "durable_semantic",
            "recallQueryClass": "durable_semantic",
            "shouldBindRecall": True,
            "confidence": 0.94,
            "winnerMargin": 0.62,
            "supportEvidence": [
                {"text": "remember", "start": 7, "end": 15},
                {"text": "what I told you your name means", "start": 16, "end": 47},
            ],
        },
        prompt_text="do you remember what I told you your name means?",
    )
    assert preserved_durable_runtime["directTurnInterpretation"]["interpretationClass"] == "durable_semantic"
    assert preserved_durable_runtime["directTurnInterpretation"]["recallQueryClass"] == "durable_semantic"
    assert preserved_durable_runtime["mainDirectTurnClass"] == "durable_semantic"
    durable_transport_contract = me_anna_ctl_core.build_turn_kernel_transport_contract(
        {
            "selfRoutingShadow": {"interpretationFamily": "route_inherit"},
            "turnSelfPacket": {"routeFamily": "awareness_self"},
            "directTurnInterpretation": preserved_durable_runtime["directTurnInterpretation"],
            "mainDirectTurnClass": "durable_semantic",
        }
    )
    assert durable_transport_contract["controllerOwnedSelfTurn"] is False
    assert durable_transport_contract["targetedSelfFamily"] is False
    preserved_history_runtime = me_anna_ctl_core.apply_direct_turn_interpretation_runtime_state(
        {},
        {
            "interpretationClass": "history_archive",
            "mainDirectTurnClass": "history_archive",
            "recallQueryClass": "history_archive",
            "shouldBindRecall": True,
            "confidence": 0.95,
            "winnerMargin": 0.78,
        },
        prompt_text="what questions did i ask you so far today?",
    )
    assert preserved_history_runtime["mainDirectTurnClass"] == "history_archive"
    assert preserved_history_runtime["recallQueryClass"] == "history_archive"
    history_pack = me_anna_ctl_core.build_ordinary_turn_evidence_pack(
        sqlite3.connect(":memory:"),
        pathlib.Path(__file__).resolve().parents[1],
        'what answer did you give before when i asked you "what organs do you have"?',
        semantic_family="none",
        session_key="agent:main:telegram:direct:685428367",
        runtime={},
        explicit_recall_query_class="history_archive",
    )
    assert history_pack["route"]["primaryEvidenceFamily"] == "history_archive_recall"
    direct_runtime_interpretation = me_anna_ctl_core.normalize_direct_turn_interpretation_payload(
        {
            "interpretation_class": "self_runtime",
            "wants_depth": False,
            "confidence": 0.93,
            "winner_margin": 0.44,
            "needs_clarification": False,
            "clarification_question": "",
            "safe_abstain_reason": "",
            "quoted_support_spans": [{"text": "temporal", "start": 26, "end": 34}],
            "rationale_short": "Direct-turn semantic judge bound the utterance to self runtime.",
        },
        raw_utterance="what ca you tell me about temporal?",
    )
    applied_runtime = me_anna_ctl_core.apply_direct_turn_interpretation_runtime_state(
        {
            "selfDoctrineRegistry": me_anna_ctl_core.default_self_doctrine_registry(),
            "turnSelfPacket": {"turnId": "turn-direct-runtime", "promptPreview": "what ca you tell me about temporal?"},
        },
        direct_runtime_interpretation,
        prompt_text="what ca you tell me about temporal?",
    )
    assert applied_runtime["mainDirectTurnClass"] == "self_truth_short"
    assert applied_runtime["selfAnswerSurfaceClass"] == "current_self_runtime"
    assert applied_runtime["controllerTruthFamilyClass"] == "self_runtime"
    assert applied_runtime["directTurnInterpretation"]["activeReferentId"] == "temporal_orchestration"
    interpreted_fastpath = me_anna_ctl_core.build_controller_truth_self_fastpath_consult_parse(
        "what ca you tell me about temporal?",
        runtime=applied_runtime,
        local_consult_parse={},
        direct_turn_interpretation=applied_runtime.get("directTurnInterpretation"),
    )
    assert interpreted_fastpath["consult_target"] == "controller_truth"
    assert interpreted_fastpath["consult_class"] == "self_identity"
    interpreted_facet = me_anna_ctl_core.resolve_self_turn_facet_and_topic_anchor(applied_runtime)
    assert interpreted_facet["facet"] == "self_runtime"
    assert (
        me_anna_ctl_core.classify_main_direct_turn_class(
            "what ca you tell me about temporal?",
            session_key="agent:main:telegram:direct:685428367",
            direct_turn_interpretation=applied_runtime.get("directTurnInterpretation"),
        )
        == "self_truth_short"
    )
    clarified_interpretation = me_anna_ctl_core.normalize_direct_turn_interpretation_payload(
        codex_direct_turn_semantic_judge.derive_direct_turn_interpretation_from_raw(
            "tell me in detail about this temportal.",
            {
                "raw_utterance": "tell me in detail about this temportal.",
                "source_surface": "telegram",
                "timestamp": "2026-04-12T16:00:00Z",
                "session_key": "agent:main:telegram:direct:685428367",
                "message_id": "2",
                "reply_target": "",
            },
        ),
        raw_utterance="tell me in detail about this temportal.",
    )
    assert clarified_interpretation["needsClarification"] is True
    assert (
        me_anna_ctl_core.direct_turn_interpretation_reply_only_notice(clarified_interpretation)
        == clarified_interpretation["clarificationQuestion"]
    )
    unknown_surface_runtime = me_anna_ctl_core.apply_self_answer_surface_runtime_state(
        {
            "ordinaryTurnAnswerBinding": {
                "answerBindingMode": "current_self_future",
            }
        }
    )
    assert unknown_surface_runtime["selfAnswerSurfaceClass"] == "self_turn_unbound"
    assert unknown_surface_runtime["unknownSelfAnswerSurfaceClass"] == "current_self_future"
    assert unknown_surface_runtime["controllerOwnedSelfSurfaceDegraded"] is True
    assert unknown_surface_runtime["controllerOwnedSelfSurfaceDegradedReason"] == "unknown_self_answer_surface_class:current_self_future"
    assert unknown_surface_runtime["selfSurfaceRelabelOccurred"] is True
    unknown_contract = me_anna_ctl_core.normalize_controller_truth_fastpath_contract(
        {
            "ordinaryTurnConsultTarget": "controller_truth",
            "ordinaryTurnConsultDecisionSource": "direct_controller_truth",
            "unknownSelfAnswerSurfaceClass": "current_self_future",
            "controllerTruthFamilyClass": "self_runtime",
            "fastpathUsed": True,
        },
        {},
    )
    assert unknown_contract["fastpathUsed"] is False
    assert unknown_contract["fastpathClass"] == ""
    assert unknown_contract["controllerTruthFamilyClass"] == ""
    canonical_bundle = me_anna_ctl_core.build_turn_state_bundle(
        {
            "turnId": "turn-canonical",
            "sessionKey": "agent:main:telegram:direct:685428367",
            "status": "PASS",
            "gatewayIngressAt": "2026-04-12T10:00:00Z",
            "controllerTurnStartAt": "2026-04-12T10:00:01Z",
            "mainModelStartAt": "2026-04-12T10:00:02Z",
            "replyCommittedAt": "2026-04-12T10:00:03Z",
            "telegramSendStartedAt": "2026-04-12T10:00:04Z",
            "telegramSendCompletedAt": "2026-04-12T10:00:05Z",
        },
        {"turnId": "turn-canonical", "sessionKey": "agent:main:telegram:direct:685428367"},
        {},
    )
    assert canonical_bundle["controllerTurnStartAt"] == "2026-04-12T10:00:01Z"
    assert "gatewayIngressAt" not in canonical_bundle
    assert "mainModelStartAt" not in canonical_bundle
    assert "replyCommittedAt" not in canonical_bundle
    assert "telegramSendStartedAt" not in canonical_bundle
    assert "telegramSendCompletedAt" not in canonical_bundle
    reply_choice_bundle = me_anna_ctl_core.persist_turn_end_reply_choice_surface(
        pathlib.Path("."),
        "turn-x",
        {"turnId": "turn-x"},
        {"available": True, "sessionKey": "agent:main:telegram:direct:685428367"},
    )
    assert reply_choice_bundle["replyChoiceAnchor"]["available"] is True
    bound_term_bundle = me_anna_ctl_core.persist_turn_end_bound_term_drilldown_surface(
        pathlib.Path("."),
        "turn-x",
        {"turnId": "turn-x"},
        {"available": True, "sessionKey": "agent:main:telegram:direct:685428367"},
    )
    assert bound_term_bundle["boundTermDrilldownIndex"]["available"] is True

    recall_family = me_anna_recall_family.review_recall_family(
        prompt_text="do you remember what I told you your name means?"
    )
    assert recall_family["recallQueryClass"] == "durable_semantic"
    assert recall_family["shouldBindRecall"] is True

    with tempfile.TemporaryDirectory() as tmp:
        workspace = pathlib.Path(tmp)
        turn_state_dir = workspace / "brain" / "_state" / "lifecycle" / "turn-state"
        turn_state_dir.mkdir(parents=True, exist_ok=True)
        sample = {
            "turnId": "dup-turn",
            "sessionKey": "agent:main:telegram:direct:685428367",
            "sourceMessageId": "2614",
            "createdAt": me_anna_ctl_core.now_iso(),
        }
        (turn_state_dir / "dup-turn.json").write_text(json.dumps(sample), encoding="utf-8")
        found = me_anna_ctl_core.find_recent_turn_bundle_by_session_message_id(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            source_message_id="2614",
        )
        assert found["turnId"] == "dup-turn"

    print("PASS turn_start_self_fastpath_selftest")


if __name__ == "__main__":
    main()
