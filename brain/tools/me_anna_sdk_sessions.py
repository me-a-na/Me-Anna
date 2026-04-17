from __future__ import annotations

from typing import Any

import me_anna_sdk_registry as sdk_registry


def normalize_transport_evidence(payload: dict[str, Any] | None) -> dict[str, Any]:
    item = payload if isinstance(payload, dict) else {}
    return {
        "transportSessionId": sdk_registry.coerce_text(item.get("transportSessionId")),
        "sessionFile": sdk_registry.coerce_text(item.get("sessionFile")),
        "sessionFileRowCount": max(0, sdk_registry.coerce_int(item.get("sessionFileRowCount"))),
        "sessionFileByteSize": max(0, sdk_registry.coerce_int(item.get("sessionFileByteSize"))),
        "lastObservedInputTokens": max(0, sdk_registry.coerce_int(item.get("lastObservedInputTokens"))),
        "lastObservedCacheRead": max(0, sdk_registry.coerce_int(item.get("lastObservedCacheRead"))),
        "rotationAttempted": sdk_registry.coerce_bool(item.get("rotationAttempted")),
        "preRotationTransportSessionId": sdk_registry.coerce_text(item.get("preRotationTransportSessionId")),
        "postRotationTransportSessionId": sdk_registry.coerce_text(item.get("postRotationTransportSessionId")),
        "preRotationObservedInputTokens": max(0, sdk_registry.coerce_int(item.get("preRotationObservedInputTokens"))),
        "preRotationObservedCacheRead": max(0, sdk_registry.coerce_int(item.get("preRotationObservedCacheRead"))),
        "postRotationObservedInputTokens": max(0, sdk_registry.coerce_int(item.get("postRotationObservedInputTokens"))),
        "postRotationObservedCacheRead": max(0, sdk_registry.coerce_int(item.get("postRotationObservedCacheRead"))),
        "rotationRetryPerformed": sdk_registry.coerce_bool(item.get("rotationRetryPerformed")),
        "archiveReason": sdk_registry.coerce_text(item.get("archiveReason")),
        "turnSelfPacketHash": sdk_registry.coerce_text(item.get("turnSelfPacketHash")),
        "routeFamily": sdk_registry.coerce_text(item.get("routeFamily")),
        "consultClass": sdk_registry.coerce_text(item.get("consultClass")),
        "consultTarget": sdk_registry.coerce_text(item.get("consultTarget")),
        "selfTurnFacet": sdk_registry.coerce_text(item.get("selfTurnFacet")),
        "activeReferentId": sdk_registry.coerce_text(item.get("activeReferentId")),
        "activeReferentKind": sdk_registry.coerce_text(item.get("activeReferentKind")),
        "renderPermissionClass": sdk_registry.coerce_text(item.get("renderPermissionClass")),
        "selfAnswerSurfaceClass": sdk_registry.coerce_text(item.get("selfAnswerSurfaceClass")),
        "selfAnswerSurfaceId": sdk_registry.coerce_text(item.get("selfAnswerSurfaceId")),
        "selfAnswerSurfaceSummary": sdk_registry.coerce_text(item.get("selfAnswerSurfaceSummary")),
    }


def transport_session_is_stale(
    evidence: dict[str, Any] | None, config: dict[str, Any] | None = None
) -> tuple[bool, list[str]]:
    item = normalize_transport_evidence(evidence)
    cfg = config if isinstance(config, dict) else sdk_registry.default_runtime_config()
    if not bool(cfg.get("ordinaryMainSessionRotationEnabled")):
        return False, []
    reasons: list[str] = []
    if max(0, sdk_registry.coerce_int(item.get("lastObservedInputTokens"))) > max(
        0, sdk_registry.coerce_int(cfg.get("ordinaryMainProviderInputCeiling"), 96000)
    ):
        reasons.append("provider_input_ceiling")
    if max(0, sdk_registry.coerce_int(item.get("lastObservedCacheRead"))) >= max(
        0, sdk_registry.coerce_int(cfg.get("ordinaryMainProviderCacheReadCeiling"), 128000)
    ):
        reasons.append("provider_cache_read_ceiling")
    if max(0, sdk_registry.coerce_int(item.get("sessionFileByteSize"))) > max(
        0, sdk_registry.coerce_int(cfg.get("ordinaryMainSessionMaxBytes"), 1_048_576)
    ):
        reasons.append("session_file_size_ceiling")
    if max(0, sdk_registry.coerce_int(item.get("sessionFileRowCount"))) > max(
        0, sdk_registry.coerce_int(cfg.get("ordinaryMainSessionMaxRows"), 250)
    ):
        reasons.append("session_row_count_ceiling")
    return bool(reasons), reasons


def build_transport_session_policy(
    *,
    session_key: str,
    turn_id: str,
    request_id: str,
    context_profile: str,
    budget: dict[str, Any] | None,
    transport_evidence: dict[str, Any] | None,
    turn_kernel: dict[str, Any] | None = None,
    main_visible_handoff: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = config if isinstance(config, dict) else sdk_registry.default_runtime_config()
    budget_item = budget if isinstance(budget, dict) else {}
    evidence = normalize_transport_evidence(transport_evidence)
    kernel = turn_kernel if isinstance(turn_kernel, dict) else {}
    budget_action = sdk_registry.coerce_text(budget_item.get("policyAction")) or "allow"
    budget_class = sdk_registry.coerce_text(budget_item.get("budgetClass")) or "unknown"
    stale, stale_reasons = transport_session_is_stale(evidence, cfg)
    controller_owned_self_turn = sdk_registry.coerce_bool(kernel.get("controllerOwnedSelfTurn")) or sdk_registry.coerce_bool(kernel.get("targetedSelfFamily"))
    mismatch_reasons: list[str] = []
    if controller_owned_self_turn:
        kernel_packet_hash = sdk_registry.coerce_text(kernel.get("turnSelfPacketHash"))
        evidence_packet_hash = sdk_registry.coerce_text(evidence.get("turnSelfPacketHash"))
        if kernel_packet_hash and evidence_packet_hash and kernel_packet_hash != evidence_packet_hash:
            mismatch_reasons.append("packet_hash_mismatch")
        elif kernel_packet_hash and not evidence_packet_hash and sdk_registry.coerce_text(evidence.get("transportSessionId")):
            mismatch_reasons.append("missing_packet_hash_alignment")
        for field_name in (
            "routeFamily",
            "consultClass",
            "consultTarget",
            "selfTurnFacet",
            "activeReferentId",
            "activeReferentKind",
            "renderPermissionClass",
            "selfAnswerSurfaceClass",
        ):
            kernel_value = sdk_registry.coerce_text(kernel.get(field_name))
            evidence_value = sdk_registry.coerce_text(evidence.get(field_name))
            if kernel_value and evidence_value and kernel_value != evidence_value:
                mismatch_reasons.append(field_name.lower() + "_mismatch")
    session_mode = "reuse"
    reason = "transport session is within ordinary main bounds"
    retry_after_rotate = 0
    normalized_context_profile = "recovery_debug" if sdk_registry.coerce_text(context_profile) == "recovery_debug" else "ordinary_hot"
    if budget_action == "fail_closed":
        session_mode = "fail_closed"
        reason = (
            sdk_registry.coerce_text(budget_item.get("reason"))
            or "ordinary main turn remained over budget after bounded compaction"
        )
    elif controller_owned_self_turn and (
        not sdk_registry.coerce_text(kernel.get("turnSelfPacketHash"))
        or not sdk_registry.coerce_text(kernel.get("renderPermissionClass"))
    ):
        session_mode = "fail_closed"
        reason = "controller-owned self turn is missing packet/seal transport contract fields"
    elif (stale or mismatch_reasons) and not bool(evidence.get("rotationAttempted")):
        session_mode = "rotate_before_call"
        reason = sdk_registry.normalize_preview(
            "ordinary main transport session requires rotation: %s"
            % ", ".join([*stale_reasons, *mismatch_reasons]),
            220,
        )
        retry_after_rotate = max(
            0, sdk_registry.coerce_int(cfg.get("ordinaryMainRetryAfterRotate"), 1)
        )
    elif (stale or mismatch_reasons) and bool(evidence.get("rotationAttempted")):
        session_mode = "fail_closed"
        reason = sdk_registry.normalize_preview(
            "ordinary main transport session remained incompatible after one rotate attempt: %s"
            % ", ".join([*stale_reasons, *mismatch_reasons]),
            220,
        )
    return {
        "sessionMode": session_mode,
        "contextProfile": normalized_context_profile,
        "retryAfterRotate": retry_after_rotate,
        "allowRecallInjection": True,
        "allowStartupContinuityInjection": bool(
            normalized_context_profile == "recovery_debug"
            or (
                normalized_context_profile == "ordinary_hot"
                and bool(cfg.get("ordinaryMainIncludeStartupContinuityByDefault"))
            )
        ),
        "allowPolicyInjection": bool(
            normalized_context_profile == "recovery_debug"
            or (
                normalized_context_profile == "ordinary_hot"
                and bool(cfg.get("ordinaryMainIncludePolicyContextByDefault"))
            )
        ),
        "budgetClass": budget_class,
        "budgetAction": budget_action,
        "controllerOwnedSelfTurn": controller_owned_self_turn,
        "controllerContextCarrierMode": sdk_registry.coerce_text(kernel.get("controllerContextCarrierMode")) or ("authoritative_self_turn" if controller_owned_self_turn else ""),
        "targetedSelfFamily": controller_owned_self_turn,
        "turnSelfPacketHash": sdk_registry.coerce_text(kernel.get("turnSelfPacketHash")),
        "routeFamily": sdk_registry.coerce_text(kernel.get("routeFamily")),
        "consultClass": sdk_registry.coerce_text(kernel.get("consultClass")),
        "consultTarget": sdk_registry.coerce_text(kernel.get("consultTarget")),
        "selfTurnFacet": sdk_registry.coerce_text(kernel.get("selfTurnFacet")),
        "activeReferentId": sdk_registry.coerce_text(kernel.get("activeReferentId")),
        "activeReferentKind": sdk_registry.coerce_text(kernel.get("activeReferentKind")),
        "renderPermissionClass": sdk_registry.coerce_text(kernel.get("renderPermissionClass")),
        "selfAnswerSurfaceClass": sdk_registry.coerce_text(kernel.get("selfAnswerSurfaceClass")),
        "selfAnswerSurfaceId": sdk_registry.coerce_text(kernel.get("selfAnswerSurfaceId")),
        "selfAnswerSurfaceSummary": sdk_registry.coerce_text(kernel.get("selfAnswerSurfaceSummary")),
        "mainVisibleHandoff": dict(main_visible_handoff) if isinstance(main_visible_handoff, dict) else {},
        "reason": reason,
        "transportSessionEvidence": evidence,
        "requestId": sdk_registry.coerce_text(request_id),
        "turnId": sdk_registry.coerce_text(turn_id),
        "sessionKey": sdk_registry.coerce_text(session_key),
        "createdAt": sdk_registry.coerce_text(budget_item.get("createdAt")) or sdk_registry.now_iso(),
    }
