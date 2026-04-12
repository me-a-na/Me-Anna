#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import tempfile

import me_anna_sdk_input_filters
import me_anna_sdk_registry
import me_anna_sdk_sessions
import me_anna_sdk_tool_trim


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sdk-sessions-selftest-") as tmp:
        workspace = pathlib.Path(tmp)
        cfg = me_anna_sdk_registry.load_runtime_config(workspace)
        _assert(bool(cfg.get("ordinaryMainSessionRotationEnabled")), "default SDK config should enable ordinary main rotation")

        profile = me_anna_sdk_input_filters.classify_context_profile(
            prompt_text="who are you?",
            turn_mode="interactive_execute",
            prompt_flags={},
        )
        _assert(profile == "ordinary_hot", "ordinary identity turn should stay on ordinary_hot profile")
        identity_query = me_anna_sdk_input_filters.classify_memory_query(
            prompt_text="who are you?",
            prompt_flags={},
        )
        _assert(
            identity_query.get("memoryQueryClass") == "controller_truth_only",
            "identity prompt should remain controller_truth_only for memory routing",
        )
        runtime_query = me_anna_sdk_input_filters.classify_memory_query(
            prompt_text="do you know what temporal is currently doing for you?",
            prompt_flags={},
        )
        _assert(
            runtime_query.get("memoryQueryClass") == "controller_truth_only",
            "runtime self prompt should remain controller_truth_only for memory routing",
        )

        history_profile = me_anna_sdk_input_filters.classify_context_profile(
            prompt_text="what did i say earlier?",
            turn_mode="interactive_execute",
            prompt_flags={},
        )
        _assert(history_profile == "ordinary_hot", "explicit history prompt should stay on ordinary_hot after recall profile collapse")
        yesterday_profile = me_anna_sdk_input_filters.classify_context_profile(
            prompt_text="do you have any idea what we were talking about yesterday, can you recall?",
            turn_mode="interactive_execute",
            prompt_flags={},
        )
        _assert(yesterday_profile == "ordinary_hot", "yesterday recall prompt should stay on ordinary_hot after recall profile collapse")
        semantic_profile = me_anna_sdk_input_filters.classify_context_profile(
            prompt_text="what preferences of mine do you remember?",
            turn_mode="interactive_execute",
            prompt_flags={},
        )
        _assert(semantic_profile == "ordinary_hot", "preference recall prompt should stay on ordinary_hot after recall profile collapse")
        semantic_query = me_anna_sdk_input_filters.classify_memory_query(
            prompt_text="what preferences of mine do you remember?",
            prompt_flags={},
        )
        _assert(
            semantic_query.get("memoryQueryClass") == "durable_semantic",
            "preference recall prompt should classify as durable_semantic",
        )

        stale_evidence = {
            "transportSessionId": "sess-old",
            "sessionFileRowCount": 818,
            "sessionFileByteSize": 3_120_842,
            "lastObservedInputTokens": 692_086,
            "lastObservedCacheRead": 0,
        }
        stale, reasons = me_anna_sdk_sessions.transport_session_is_stale(stale_evidence, cfg)
        _assert(stale, "large observed transport session should be stale")
        _assert("provider_input_ceiling" in reasons, "input ceiling should contribute to staleness")

        policy = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-1",
            request_id="req-1",
            context_profile="ordinary_hot",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence=stale_evidence,
            config=cfg,
        )
        _assert(policy.get("sessionMode") == "rotate_before_call", "stale main session should rotate before call")
        _assert(policy.get("retryAfterRotate") == 1, "rotate policy should retry once")

        fail_closed = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-2",
            request_id="req-2",
            context_profile="ordinary_hot",
            budget={"budgetClass": "over_budget", "policyAction": "fail_closed", "reason": "still too large"},
            transport_evidence=stale_evidence,
            config=cfg,
        )
        _assert(fail_closed.get("sessionMode") == "fail_closed", "controller fail_closed budget should dominate rotation")

        semantic_policy = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-semantic",
            request_id="req-semantic",
            context_profile="semantic_retrieval",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence={"transportSessionId": "sess-semantic"},
            config=cfg,
        )
        _assert(semantic_policy.get("contextProfile") == "ordinary_hot", "legacy semantic_retrieval profile should normalize to ordinary_hot")
        _assert(bool(semantic_policy.get("allowRecallInjection")), "semantic retrieval should keep recall injection enabled")
        _assert(
            not bool(semantic_policy.get("allowStartupContinuityInjection")),
            "semantic retrieval should not inject startup continuity",
        )
        _assert(
            not bool(semantic_policy.get("allowPolicyInjection")),
            "semantic retrieval should not inject policy context",
        )
        history_policy = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-history",
            request_id="req-history",
            context_profile="history_retrieval",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence={"transportSessionId": "sess-history"},
            config=cfg,
        )
        _assert(history_policy.get("contextProfile") == "ordinary_hot", "legacy history_retrieval profile should normalize to ordinary_hot")

        targeted_kernel = {
            "controllerOwnedSelfTurn": True,
            "controllerContextCarrierMode": "authoritative_self_turn",
            "turnSelfPacketHash": "packet-new",
            "routeFamily": "awareness_self",
            "consultClass": "self_identity",
            "consultTarget": "both",
            "activeReferentId": "temporal_orchestration",
            "activeReferentKind": "organ",
            "renderPermissionClass": "main_visible_current_truth",
        }
        targeted_mismatch = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-3",
            request_id="req-3",
            context_profile="ordinary_hot",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence={
                "transportSessionId": "sess-stale-self",
                "turnSelfPacketHash": "packet-old",
                "routeFamily": "continuity_reentry",
                "consultClass": "operator_relationship",
                "consultTarget": "backvoice",
                "activeReferentId": "11d_learning",
                "activeReferentKind": "organ",
                "renderPermissionClass": "main_visible_current_truth",
            },
            turn_kernel=targeted_kernel,
            config=cfg,
        )
        _assert(targeted_mismatch.get("sessionMode") == "rotate_before_call", "packet mismatch on a controller-owned self turn should rotate before call")
        _assert(bool(targeted_mismatch.get("controllerOwnedSelfTurn")), "transport policy should preserve the controller-owned self-turn marker")
        targeted_match = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-3b",
            request_id="req-3b",
            context_profile="ordinary_hot",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence={
                "transportSessionId": "sess-fresh-self",
                "turnSelfPacketHash": "packet-new",
                "routeFamily": "awareness_self",
                "consultClass": "self_identity",
                "consultTarget": "both",
                "selfTurnFacet": "organ_role_map",
                "activeReferentId": "temporal_orchestration",
                "activeReferentKind": "organ",
                "renderPermissionClass": "main_visible_current_truth",
                "selfAnswerSurfaceClass": "current_self_topology",
                "selfAnswerSurfaceId": "temporal_orchestration",
            },
            turn_kernel={
                **targeted_kernel,
                "selfTurnFacet": "organ_role_map",
                "selfAnswerSurfaceClass": "current_self_topology",
                "selfAnswerSurfaceId": "temporal_orchestration",
            },
            config=cfg,
        )
        _assert(targeted_match.get("sessionMode") == "reuse", "matching packet/seal evidence on a controller-owned self turn should reuse the session",)
        targeted_fail = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-4",
            request_id="req-4",
            context_profile="ordinary_hot",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence={
                "transportSessionId": "sess-stale-self",
                "rotationAttempted": True,
                "turnSelfPacketHash": "packet-old",
                "routeFamily": "continuity_reentry",
                "consultClass": "operator_relationship",
                "consultTarget": "backvoice",
                "activeReferentId": "11d_learning",
                "activeReferentKind": "organ",
                "renderPermissionClass": "main_visible_current_truth",
            },
            turn_kernel=targeted_kernel,
            config=cfg,
        )
        _assert(targeted_fail.get("sessionMode") == "fail_closed", "packet mismatch after one rotate attempt should fail closed")
        missing_kernel_fields = me_anna_sdk_sessions.build_transport_session_policy(
            session_key="agent:main:telegram:direct:685428367",
            turn_id="turn-5",
            request_id="req-5",
            context_profile="ordinary_hot",
            budget={"budgetClass": "normal", "policyAction": "allow", "createdAt": "2026-04-01T18:02:34Z"},
            transport_evidence={"transportSessionId": "sess-any"},
            turn_kernel={"controllerOwnedSelfTurn": True},
            config=cfg,
        )
        _assert(missing_kernel_fields.get("sessionMode") == "fail_closed", "controller-owned self turns without packet/seal transport contract fields should fail closed")

        trimmed = me_anna_sdk_tool_trim.apply_controller_context_profile(
            [
                {
                    "key": "continuity",
                    "bucket": "hidden",
                    "text": "x" * 1500,
                    "compactText": "Continuity summary retained.",
                }
            ],
            profile="ordinary_hot",
        )
        _assert(trimmed.get("trimmedSectionKeys") == ["continuity"], "ordinary_hot controller trim should compact bulky continuity blocks")

        record = me_anna_sdk_registry.record_sdk_runtime_event(
            workspace,
            {
                "eventType": "main_transport_policy",
                "sessionMode": "rotate_before_call",
                "contextProfile": "ordinary_hot",
                "requestId": "req-1",
            },
        )
        summary = me_anna_sdk_registry.sdk_runtime_summary(record.get("state"))
        _assert(bool(summary.get("latestMainTransportPolicy")), "SDK runtime summary should expose latest transport policy")

    print("PASS sdk_sessions_shaping_selftest")


if __name__ == "__main__":
    main()
