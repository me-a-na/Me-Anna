from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl_core
import me_anna_recall_family


def main() -> None:
    source_text = pathlib.Path(me_anna_ctl_core.__file__).read_text(encoding="utf-8")
    assert source_text.count("write_json_file(workspace / turn_state_bundle_rel(turn_id), turn_bundle)") == 1
    assert source_text.count("write_json_file(workspace / turn_state_bundle_rel(turn_id), turn_state_bundle)") == 1
    assert '"nonCanonicalReplay": True' in source_text
    assert '"canonicalTurnStateWritten": False' in source_text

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
    assert me_anna_ctl_core.prompt_is_plain_self_topology_turn("what is your topology?")
    assert me_anna_ctl_core.prompt_is_plain_self_update_turn("what is your current self update?")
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
            "preferredCurrentSelfIdentityAnswer": {
                "summary": "ME-ANNA is a bounded operator-facing self-system."
            },
        },
        "who are you?",
    )
    assert direct_text.startswith("I am ")
    assert direct_surface["surfaceClass"] == "current_self_identity"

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
