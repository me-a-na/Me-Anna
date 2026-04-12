from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

SDK_RUNTIME_CONFIG_REL = pathlib.Path("brain") / "config" / "me_anna_sdk_runtime.json"
SDK_RUNTIME_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "sdk-runtime-state.json"
SDK_RUNTIME_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "sdk-runtime-events.jsonl"
SDK_RUNTIME_EVENTS_ARCHIVE_DIR_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "sdk-runtime-events-archive"
ARCHIVE_LIMIT = 12
SYNTHETIC_SESSION_EXACT = {"__no_session__", "__idle__"}
SYNTHETIC_SESSION_PREFIXES = (
    "me-anna-regression-",
    "anon:",
    "agent:main:anon:",
    "agent:main:sdk-shadow-",
    "agent:backvoice:sdk-handshake:",
)
SYNTHETIC_TRANSPORT_EVENT_TYPES = {
    "main_transport_policy",
    "main_transport_observation",
    "main_transport_rotation",
}
SHADOW_COMPARISON_CLASSES = {"local_proof", "live_shadow"}
SHADOW_GATE_STATES = {"disabled", "collecting", "ready_for_sdk_2c", "auto_disabled"}
CUTOVER_AUDIT_MODES = {"sync_first_10_turns"}
CUTOVER_GATE_STATES = {"disabled", "cutover_collecting", "cutover_ready_to_widen", "auto_disabled"}
CUTOVER_FAMILY_GATE_STATES = {"collecting", "qualified", "auto_disabled"}
LEGACY_TO_CANONICAL_CUTOVER_CONSULT_CLASS = {
    "self_identity": "self_identity",
    "relationship_policy": "operator_relationship",
    "operator_relationship": "operator_relationship",
    "meaning_mission": "meaning_reflection",
    "meaning_reflection": "meaning_reflection",
    "uncertainty_reflection": "uncertainty_assessment",
    "uncertainty_assessment": "uncertainty_assessment",
    "world_runtime": "world_runtime",
    "mutation_planning": "mutation_planning",
    "consequence_boundary": "consequence_boundary",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def coerce_string_list(value: Any, *, max_items: int = 12) -> list[str]:
    items = value if isinstance(value, list) else [item.strip() for item in coerce_text(value).split(",") if item.strip()]
    normalized: list[str] = []
    for item in items:
        text = coerce_text(item)
        if not text or text in normalized:
            continue
        normalized.append(text)
        if len(normalized) >= max_items:
            break
    return normalized


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def read_json(path: pathlib.Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def write_jsonl_lines(path: pathlib.Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(line if line.endswith("\n") else line + "\n" for line in lines)
    path.write_text(body, encoding="utf-8")


def is_synthetic_session_key(session_key: Any) -> bool:
    normalized = coerce_text(session_key)
    if not normalized:
        return False
    if normalized in SYNTHETIC_SESSION_EXACT:
        return True
    return any(normalized.startswith(prefix) for prefix in SYNTHETIC_SESSION_PREFIXES)


def is_synthetic_transport_event(event: Any) -> bool:
    item = event if isinstance(event, dict) else {}
    return (
        coerce_text(item.get("eventType")) in SYNTHETIC_TRANSPORT_EVENT_TYPES
        and is_synthetic_session_key(item.get("sessionKey"))
    )


def normalize_shadow_comparison_class(value: Any, session_key: Any = "") -> str:
    normalized = coerce_text(value).lower()
    if normalized in SHADOW_COMPARISON_CLASSES:
        return normalized
    session_text = coerce_text(session_key).lower()
    if "shadow-proof-local" in session_text or is_synthetic_session_key(session_key):
        return "local_proof"
    return "live_shadow"


def normalize_shadow_gate_state(
    value: Any,
    *,
    enabled: bool = False,
    auto_disabled: bool = False,
    sample_goal_reached: bool = False,
) -> str:
    normalized = coerce_text(value).lower()
    if normalized in SHADOW_GATE_STATES:
        return normalized
    if auto_disabled:
        return "auto_disabled"
    if sample_goal_reached:
        return "ready_for_sdk_2c"
    if enabled:
        return "collecting"
    return "disabled"


def normalize_cutover_gate_state(
    value: Any,
    *,
    enabled: bool = False,
    auto_disabled: bool = False,
    audit_goal_reached: bool = False,
) -> str:
    normalized = coerce_text(value).lower()
    if normalized in CUTOVER_GATE_STATES:
        return normalized
    if auto_disabled:
        return "auto_disabled"
    if audit_goal_reached:
        return "cutover_ready_to_widen"
    if enabled:
        return "cutover_collecting"
    return "disabled"


def normalize_shadow_comparison_payload(
    value: Any,
    *,
    sample_cooldown_minutes: int = 5,
    gate_state: str = "",
) -> dict[str, Any]:
    payload = dict(value) if isinstance(value, dict) else {}
    if not payload:
        return {}
    comparison_class = normalize_shadow_comparison_class(payload.get("comparisonClass"), payload.get("sessionKey"))
    payload["comparisonClass"] = comparison_class
    payload["scopeSessionKey"] = coerce_text(payload.get("scopeSessionKey")) or (
        coerce_text(payload.get("sessionKey")) if comparison_class == "live_shadow" else ""
    )
    payload["sampleGoalEligible"] = (
        coerce_bool(payload.get("sampleGoalEligible"))
        if "sampleGoalEligible" in payload
        else comparison_class == "live_shadow"
    )
    payload["sampleCooldownMinutes"] = max(0, coerce_int(payload.get("sampleCooldownMinutes"), sample_cooldown_minutes))
    payload["gateStateAtRecord"] = normalize_shadow_gate_state(
        payload.get("gateStateAtRecord") or gate_state,
        enabled=comparison_class == "live_shadow",
    )
    return payload


def normalize_cutover_attempt_payload(value: Any, *, gate_state: str = "") -> dict[str, Any]:
    payload = dict(value) if isinstance(value, dict) else {}
    if not payload:
        return {}
    return {
        "turnId": coerce_text(payload.get("turnId")),
        "sessionKey": coerce_text(payload.get("sessionKey")),
        "scopeSessionKey": coerce_text(payload.get("scopeSessionKey")),
        "consultClass": canonicalize_cutover_consult_class(payload.get("consultClass")),
        "consultTarget": coerce_text(payload.get("consultTarget")),
        "primaryStatus": coerce_text(payload.get("primaryStatus")) or "FAIL",
        "primaryWinnerUsed": coerce_bool(payload.get("primaryWinnerUsed")),
        "fallbackUsed": coerce_bool(payload.get("fallbackUsed")),
        "fallbackStatus": coerce_text(payload.get("fallbackStatus")),
        "auditRan": coerce_bool(payload.get("auditRan")),
        "auditStatus": coerce_text(payload.get("auditStatus")),
        "auditLatencyMs": max(0, coerce_int(payload.get("auditLatencyMs"))),
        "visibleLeak": coerce_bool(payload.get("visibleLeak")),
        "artifactLeak": coerce_bool(payload.get("artifactLeak")),
        "sessionResidueObserved": coerce_bool(payload.get("sessionResidueObserved")),
        "responseShapeMatch": coerce_bool(payload.get("responseShapeMatch")),
        "providerEnvelopeVersion": coerce_text(payload.get("providerEnvelopeVersion")),
        "summary": normalize_preview(payload.get("summary"), 220),
        "gateStateAtRecord": normalize_cutover_gate_state(
            payload.get("gateStateAtRecord") or gate_state,
            enabled=coerce_bool(payload.get("primaryWinnerUsed")) or coerce_bool(payload.get("fallbackUsed")),
        ),
        "createdAt": coerce_text(payload.get("createdAt")),
    }


def canonicalize_cutover_consult_class(value: Any) -> str:
    return LEGACY_TO_CANONICAL_CUTOVER_CONSULT_CLASS.get(coerce_text(value).lower(), coerce_text(value).lower())


def normalize_cutover_consult_class_allowlist(value: Any) -> list[str]:
    normalized: list[str] = []
    for item in coerce_string_list(value, max_items=12):
        key = canonicalize_cutover_consult_class(item)
        if key and key not in normalized:
            normalized.append(key)
    return normalized


def dedupe_cutover_consult_classes(values: list[Any]) -> list[str]:
    deduped: list[str] = []
    for item in values:
        key = canonicalize_cutover_consult_class(item)
        if key and key not in deduped:
            deduped.append(key)
    return deduped


def default_cutover_family_state(consult_class: Any = "self_identity", *, audit_sample_goal: int = 10) -> dict[str, Any]:
    return {
        "consultClass": canonicalize_cutover_consult_class(consult_class) or "self_identity",
        "gateState": "collecting",
        "auditSampleGoal": max(1, int(audit_sample_goal or 10)),
        "cutoverTurnCount": 0,
        "cleanCutoverTurnCount": 0,
        "fallbackCount": 0,
        "auditMismatchCount": 0,
        "auditVisibleLeakCount": 0,
        "auditArtifactLeakCount": 0,
        "auditResidueCount": 0,
        "consecutivePrimaryFailureCount": 0,
        "latestAttempt": {},
        "latestPassingAttempt": {},
        "autoDisabled": False,
        "autoDisabledAt": "",
        "autoDisableReason": "",
        "updatedAt": "",
        "summary": "",
    }


def normalize_cutover_family_state(
    consult_class: Any,
    value: Any,
    *,
    default_audit_sample_goal: int = 10,
) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    audit_sample_goal = max(1, coerce_int(payload.get("auditSampleGoal"), default_audit_sample_goal))
    clean_turns = max(0, coerce_int(payload.get("cleanCutoverTurnCount")))
    auto_disabled = coerce_bool(payload.get("autoDisabled"))
    gate_state = coerce_text(payload.get("gateState")).lower()
    if gate_state not in CUTOVER_FAMILY_GATE_STATES:
        if auto_disabled:
            gate_state = "auto_disabled"
        elif clean_turns >= audit_sample_goal:
            gate_state = "qualified"
        else:
            gate_state = "collecting"
    state = default_cutover_family_state(consult_class, audit_sample_goal=audit_sample_goal)
    state.update(
        {
            "gateState": gate_state,
            "auditSampleGoal": audit_sample_goal,
            "cutoverTurnCount": max(0, coerce_int(payload.get("cutoverTurnCount"))),
            "cleanCutoverTurnCount": clean_turns,
            "fallbackCount": max(0, coerce_int(payload.get("fallbackCount"))),
            "auditMismatchCount": max(0, coerce_int(payload.get("auditMismatchCount"))),
            "auditVisibleLeakCount": max(0, coerce_int(payload.get("auditVisibleLeakCount"))),
            "auditArtifactLeakCount": max(0, coerce_int(payload.get("auditArtifactLeakCount"))),
            "auditResidueCount": max(0, coerce_int(payload.get("auditResidueCount"))),
            "consecutivePrimaryFailureCount": max(0, coerce_int(payload.get("consecutivePrimaryFailureCount"))),
            "latestAttempt": normalize_cutover_attempt_payload(payload.get("latestAttempt"), gate_state=gate_state),
            "latestPassingAttempt": normalize_cutover_attempt_payload(payload.get("latestPassingAttempt"), gate_state=gate_state),
            "autoDisabled": auto_disabled,
            "autoDisabledAt": coerce_text(payload.get("autoDisabledAt")),
            "autoDisableReason": coerce_text(payload.get("autoDisableReason")),
            "updatedAt": coerce_text(payload.get("updatedAt")),
            "summary": coerce_text(payload.get("summary")),
        }
    )
    return state


def normalize_cutover_family_states(value: Any, *, default_audit_sample_goal: int = 10) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    normalized: dict[str, Any] = {}
    for key, item in payload.items():
        consult_class = canonicalize_cutover_consult_class(key)
        if not consult_class:
            continue
        normalized[consult_class] = normalize_cutover_family_state(
            consult_class,
            item,
            default_audit_sample_goal=default_audit_sample_goal,
        )
    return normalized


def default_runtime_config() -> dict[str, Any]:
    return {
        "kind": "me_anna_sdk_runtime_config_v1",
        "sdkAvailable": True,
        "gatewayConfigured": False,
        "gatewayMode": "none",
        "gatewayBaseUrl": "",
        "mainModelAlias": "openai-codex/gpt-5.4",
        "backvoiceModelAlias": "openai-codex/gpt-5.4",
        "sessionsEnabled": True,
        "inputFilterEnabled": True,
        "toolTrimEnabled": True,
        "streamingEnabled": False,
        "shadowMode": "off",
        "providerContractVersion": 1,
        "ordinaryMainSessionRotationEnabled": True,
        "ordinaryMainSessionMaxRows": 250,
        "ordinaryMainSessionMaxBytes": 1_048_576,
        "ordinaryMainProviderInputCeiling": 96_000,
        "ordinaryMainProviderCacheReadCeiling": 128_000,
        "ordinaryMainRetryAfterRotate": 1,
        "ordinaryMainRecallMaxItems": 4,
        "ordinaryMainRecallMaxChars": 800,
        "ordinaryMainContinuityMaxLines": 4,
        "ordinaryMainIncludeStartupContinuityByDefault": False,
        "ordinaryMainIncludePolicyContextByDefault": False,
    }


def merge_runtime_config(payload: Any | None = None) -> dict[str, Any]:
    config = default_runtime_config()
    if isinstance(payload, dict):
        config.update(payload)
    return config


def load_runtime_config(workspace: pathlib.Path) -> dict[str, Any]:
    return merge_runtime_config(read_json(workspace / SDK_RUNTIME_CONFIG_REL, {}))


def default_sdk_runtime_state(config: dict[str, Any] | None = None) -> dict[str, Any]:
    item = config if isinstance(config, dict) else default_runtime_config()
    return {
        "kind": "me_anna_sdk_runtime_state_v1",
        "sdkAvailable": bool(item.get("sdkAvailable")),
        "gatewayConfigured": bool(item.get("gatewayConfigured")),
        "gatewayMode": coerce_text(item.get("gatewayMode")) or "none",
        "gatewayBaseUrl": coerce_text(item.get("gatewayBaseUrl")),
        "mainModelAlias": coerce_text(item.get("mainModelAlias")),
        "backvoiceModelAlias": coerce_text(item.get("backvoiceModelAlias")),
        "sessionsEnabled": bool(item.get("sessionsEnabled")),
        "inputFilterEnabled": bool(item.get("inputFilterEnabled")),
        "toolTrimEnabled": bool(item.get("toolTrimEnabled")),
        "streamingEnabled": bool(item.get("streamingEnabled")),
        "shadowMode": coerce_text(item.get("shadowMode")) or "off",
        "providerContractVersion": coerce_int(item.get("providerContractVersion"), 1),
        "latestMainTransportPolicy": {},
        "latestMainTransportObservation": {},
        "latestMainTransportRotation": {},
        "mainTransportArchives": [],
        "gatewayFitState": {
            "candidate": "none",
            "useLiteLLM": False,
            "fitPassed": False,
            "requiredDistinctAuth": True,
            "mainAuthFingerprint": "",
            "backvoiceAuthFingerprint": "",
            "mainAuthProfileRef": "",
            "backvoiceAuthProfileRef": "",
            "reasons": [],
            "litellmRejectedReasons": [],
            "evaluatedAt": "",
            "summary": "Gateway fit has not been evaluated yet.",
        },
        "gatewayHandshakeState": {
            "gatewayMode": "none",
            "gatewayBaseUrl": "",
            "mainHandshake": {},
            "backvoiceHandshake": {},
            "updatedAt": "",
            "summary": "No SDK gateway handshakes recorded yet.",
        },
        "backvoiceConsultShadowState": {
            "enabled": False,
            "scope": "ordinary_turn",
            "mode": "inline_bounded",
            "activePathRef": "consult_backvoice_via_worker",
            "shadowPathRef": "me_anna_sdk_gateway.call_backvoice_lane",
            "sessionScopeMode": "preferred_operator_surface",
            "consultClassAllowlist": ["self_identity"],
            "sampleGoal": 10,
            "sampleCooldownMinutes": 1,
            "comparisonClassDefault": "live_shadow",
            "timeoutSeconds": 10,
            "latestComparison": {},
            "latestPassingComparison": {},
            "comparisonCount": 0,
            "mismatchCount": 0,
            "visibleLeakCount": 0,
            "artifactLeakCount": 0,
            "residueCount": 0,
            "liveComparisonCount": 0,
            "liveCleanComparisonCount": 0,
            "localProofComparisonCount": 0,
            "consecutiveLiveFailureCount": 0,
            "autoDisabled": False,
            "autoDisabledAt": "",
            "autoDisableReason": "",
            "gateState": "disabled",
            "lastLiveComparisonAt": "",
            "updatedAt": "",
            "summary": "Backvoice consult SDK shadow is disabled.",
        },
        "backvoiceConsultCutoverState": {
            "enabled": False,
            "scope": "ordinary_turn",
            "sessionScopeMode": "preferred_operator_surface",
            "consultClassAllowlist": ["self_identity"],
            "qualifiedFamilies": [],
            "activeWideningFamily": "",
            "familyStates": {},
            "activePathRef": "me_anna_sdk_gateway.call_backvoice_lane",
            "fallbackPathRef": "consult_backvoice_via_worker",
            "auditMode": "sync_first_10_turns",
            "timeoutSeconds": 10,
            "auditSampleGoal": 10,
            "cutoverTurnCount": 0,
            "cleanCutoverTurnCount": 0,
            "fallbackCount": 0,
            "auditMismatchCount": 0,
            "auditVisibleLeakCount": 0,
            "auditArtifactLeakCount": 0,
            "auditResidueCount": 0,
            "consecutivePrimaryFailureCount": 0,
            "autoDisabled": False,
            "autoDisabledAt": "",
            "autoDisableReason": "",
            "gateState": "disabled",
            "latestAttempt": {},
            "latestPassingAttempt": {},
            "lastCutoverAt": "",
            "updatedAt": "",
            "summary": "Backvoice consult SDK cutover is disabled.",
        },
        "summary": "SDK runtime is configured; no main transport decisions recorded yet.",
        "statePath": str(SDK_RUNTIME_STATE_REL),
        "eventsPath": str(SDK_RUNTIME_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def merge_sdk_runtime_state(
    payload: Any | None = None, config: dict[str, Any] | None = None
) -> dict[str, Any]:
    state = default_sdk_runtime_state(config)
    if isinstance(payload, dict):
        state.update(payload)
    archives = state.get("mainTransportArchives") if isinstance(state.get("mainTransportArchives"), list) else []
    state["mainTransportArchives"] = [dict(item) for item in archives if isinstance(item, dict)][-ARCHIVE_LIMIT:]
    gateway_fit = state.get("gatewayFitState") if isinstance(state.get("gatewayFitState"), dict) else {}
    state["gatewayFitState"] = {
        **default_sdk_runtime_state(config).get("gatewayFitState", {}),
        **gateway_fit,
        "reasons": [coerce_text(item) for item in gateway_fit.get("reasons", [])] if isinstance(gateway_fit.get("reasons"), list) else [],
        "litellmRejectedReasons": [coerce_text(item) for item in gateway_fit.get("litellmRejectedReasons", [])]
        if isinstance(gateway_fit.get("litellmRejectedReasons"), list)
        else [],
    }
    gateway_handshake = state.get("gatewayHandshakeState") if isinstance(state.get("gatewayHandshakeState"), dict) else {}
    state["gatewayHandshakeState"] = {
        **default_sdk_runtime_state(config).get("gatewayHandshakeState", {}),
        **gateway_handshake,
        "mainHandshake": gateway_handshake.get("mainHandshake") if isinstance(gateway_handshake.get("mainHandshake"), dict) else {},
        "backvoiceHandshake": gateway_handshake.get("backvoiceHandshake") if isinstance(gateway_handshake.get("backvoiceHandshake"), dict) else {},
    }
    backvoice_shadow = state.get("backvoiceConsultShadowState") if isinstance(state.get("backvoiceConsultShadowState"), dict) else {}
    state["backvoiceConsultShadowState"] = {
        **default_sdk_runtime_state(config).get("backvoiceConsultShadowState", {}),
        **backvoice_shadow,
        "consultClassAllowlist": coerce_string_list(backvoice_shadow.get("consultClassAllowlist")) or ["self_identity"],
        "sampleGoal": max(1, coerce_int(backvoice_shadow.get("sampleGoal"), 10)),
        "sampleCooldownMinutes": max(0, coerce_int(backvoice_shadow.get("sampleCooldownMinutes"), 1)),
        "comparisonClassDefault": normalize_shadow_comparison_class(backvoice_shadow.get("comparisonClassDefault")),
        "latestComparison": normalize_shadow_comparison_payload(
            backvoice_shadow.get("latestComparison"),
            sample_cooldown_minutes=max(0, coerce_int(backvoice_shadow.get("sampleCooldownMinutes"), 1)),
            gate_state=coerce_text(backvoice_shadow.get("gateState")),
        ),
        "latestPassingComparison": normalize_shadow_comparison_payload(
            backvoice_shadow.get("latestPassingComparison"),
            sample_cooldown_minutes=max(0, coerce_int(backvoice_shadow.get("sampleCooldownMinutes"), 1)),
            gate_state=coerce_text(backvoice_shadow.get("gateState")),
        ),
    }
    shadow_state = state["backvoiceConsultShadowState"]
    shadow_comparison_count = max(0, coerce_int(shadow_state.get("comparisonCount")))
    shadow_mismatch_count = max(0, coerce_int(shadow_state.get("mismatchCount")))
    live_comparison_count = max(0, coerce_int(shadow_state.get("liveComparisonCount")))
    live_clean_count = max(0, coerce_int(shadow_state.get("liveCleanComparisonCount")))
    local_proof_count = max(0, coerce_int(shadow_state.get("localProofComparisonCount")))
    if "liveComparisonCount" not in backvoice_shadow and "localProofComparisonCount" not in backvoice_shadow and shadow_comparison_count > 0:
        latest_class = normalize_shadow_comparison_class(
            (shadow_state.get("latestComparison") or {}).get("comparisonClass"),
            (shadow_state.get("latestComparison") or {}).get("sessionKey"),
        )
        if latest_class == "local_proof":
            local_proof_count = shadow_comparison_count
        else:
            live_comparison_count = shadow_comparison_count
            live_clean_count = max(0, shadow_comparison_count - shadow_mismatch_count)
    shadow_state["comparisonCount"] = shadow_comparison_count
    shadow_state["mismatchCount"] = shadow_mismatch_count
    shadow_state["visibleLeakCount"] = max(0, coerce_int(shadow_state.get("visibleLeakCount")))
    shadow_state["artifactLeakCount"] = max(0, coerce_int(shadow_state.get("artifactLeakCount")))
    shadow_state["residueCount"] = max(0, coerce_int(shadow_state.get("residueCount")))
    shadow_state["liveComparisonCount"] = live_comparison_count
    shadow_state["liveCleanComparisonCount"] = live_clean_count
    shadow_state["localProofComparisonCount"] = local_proof_count
    shadow_state["consecutiveLiveFailureCount"] = max(0, coerce_int(shadow_state.get("consecutiveLiveFailureCount")))
    shadow_state["autoDisabled"] = coerce_bool(shadow_state.get("autoDisabled"))
    shadow_state["autoDisabledAt"] = coerce_text(shadow_state.get("autoDisabledAt"))
    shadow_state["autoDisableReason"] = coerce_text(shadow_state.get("autoDisableReason"))
    shadow_state["lastLiveComparisonAt"] = coerce_text(shadow_state.get("lastLiveComparisonAt"))
    shadow_state["gateState"] = normalize_shadow_gate_state(
        shadow_state.get("gateState"),
        enabled=coerce_bool(shadow_state.get("enabled")),
        auto_disabled=coerce_bool(shadow_state.get("autoDisabled")),
        sample_goal_reached=live_clean_count >= max(1, coerce_int(shadow_state.get("sampleGoal"), 10)),
    )
    backvoice_cutover = state.get("backvoiceConsultCutoverState") if isinstance(state.get("backvoiceConsultCutoverState"), dict) else {}
    cutover_audit_sample_goal = max(1, coerce_int(backvoice_cutover.get("auditSampleGoal"), 10))
    family_states = normalize_cutover_family_states(
        backvoice_cutover.get("familyStates"),
        default_audit_sample_goal=cutover_audit_sample_goal,
    )
    if not family_states:
        migrated_class = canonicalize_cutover_consult_class(
            ((backvoice_cutover.get("latestPassingAttempt") or {}) if isinstance(backvoice_cutover.get("latestPassingAttempt"), dict) else {}).get("consultClass")
            or ((backvoice_cutover.get("latestAttempt") or {}) if isinstance(backvoice_cutover.get("latestAttempt"), dict) else {}).get("consultClass")
            or "self_identity"
        )
        family_states[migrated_class] = normalize_cutover_family_state(
            migrated_class,
            {
                "gateState": backvoice_cutover.get("gateState"),
                "auditSampleGoal": cutover_audit_sample_goal,
                "cutoverTurnCount": backvoice_cutover.get("cutoverTurnCount"),
                "cleanCutoverTurnCount": backvoice_cutover.get("cleanCutoverTurnCount"),
                "fallbackCount": backvoice_cutover.get("fallbackCount"),
                "auditMismatchCount": backvoice_cutover.get("auditMismatchCount"),
                "auditVisibleLeakCount": backvoice_cutover.get("auditVisibleLeakCount"),
                "auditArtifactLeakCount": backvoice_cutover.get("auditArtifactLeakCount"),
                "auditResidueCount": backvoice_cutover.get("auditResidueCount"),
                "consecutivePrimaryFailureCount": backvoice_cutover.get("consecutivePrimaryFailureCount"),
                "latestAttempt": backvoice_cutover.get("latestAttempt"),
                "latestPassingAttempt": backvoice_cutover.get("latestPassingAttempt"),
                "autoDisabled": backvoice_cutover.get("autoDisabled"),
                "autoDisabledAt": backvoice_cutover.get("autoDisabledAt"),
                "autoDisableReason": backvoice_cutover.get("autoDisableReason"),
                "updatedAt": backvoice_cutover.get("updatedAt"),
                "summary": backvoice_cutover.get("summary"),
            },
            default_audit_sample_goal=cutover_audit_sample_goal,
        )
    qualified_families = dedupe_cutover_consult_classes(
        coerce_string_list(backvoice_cutover.get("qualifiedFamilies"), max_items=12)
        + [key for key, item in family_states.items() if coerce_text((item or {}).get("gateState")) == "qualified"]
    )
    active_widening_family = canonicalize_cutover_consult_class(backvoice_cutover.get("activeWideningFamily"))
    if active_widening_family and active_widening_family not in family_states:
        family_states[active_widening_family] = normalize_cutover_family_state(
            active_widening_family,
            {},
            default_audit_sample_goal=cutover_audit_sample_goal,
        )
    if active_widening_family in qualified_families:
        active_widening_family = ""
    state["backvoiceConsultCutoverState"] = {
        **default_sdk_runtime_state(config).get("backvoiceConsultCutoverState", {}),
        **backvoice_cutover,
        "consultClassAllowlist": dedupe_cutover_consult_classes(
            normalize_cutover_consult_class_allowlist(backvoice_cutover.get("consultClassAllowlist")) or ["self_identity"]
            + qualified_families
            + ([active_widening_family] if active_widening_family else [])
        ),
        "qualifiedFamilies": qualified_families,
        "activeWideningFamily": active_widening_family,
        "familyStates": family_states,
        "auditMode": coerce_text(backvoice_cutover.get("auditMode")) if coerce_text(backvoice_cutover.get("auditMode")) in CUTOVER_AUDIT_MODES else "sync_first_10_turns",
        "timeoutSeconds": max(5, coerce_int(backvoice_cutover.get("timeoutSeconds"), 10)),
        "auditSampleGoal": cutover_audit_sample_goal,
        "latestAttempt": normalize_cutover_attempt_payload(
            backvoice_cutover.get("latestAttempt"),
            gate_state=coerce_text(backvoice_cutover.get("gateState")),
        ),
        "latestPassingAttempt": normalize_cutover_attempt_payload(
            backvoice_cutover.get("latestPassingAttempt"),
            gate_state=coerce_text(backvoice_cutover.get("gateState")),
        ),
    }
    cutover_state = state["backvoiceConsultCutoverState"]
    cutover_state["cutoverTurnCount"] = max(0, coerce_int(cutover_state.get("cutoverTurnCount")))
    cutover_state["cleanCutoverTurnCount"] = max(0, coerce_int(cutover_state.get("cleanCutoverTurnCount")))
    cutover_state["fallbackCount"] = max(0, coerce_int(cutover_state.get("fallbackCount")))
    cutover_state["auditMismatchCount"] = max(0, coerce_int(cutover_state.get("auditMismatchCount")))
    cutover_state["auditVisibleLeakCount"] = max(0, coerce_int(cutover_state.get("auditVisibleLeakCount")))
    cutover_state["auditArtifactLeakCount"] = max(0, coerce_int(cutover_state.get("auditArtifactLeakCount")))
    cutover_state["auditResidueCount"] = max(0, coerce_int(cutover_state.get("auditResidueCount")))
    cutover_state["consecutivePrimaryFailureCount"] = max(0, coerce_int(cutover_state.get("consecutivePrimaryFailureCount")))
    cutover_state["autoDisabled"] = coerce_bool(cutover_state.get("autoDisabled"))
    cutover_state["autoDisabledAt"] = coerce_text(cutover_state.get("autoDisabledAt"))
    cutover_state["autoDisableReason"] = coerce_text(cutover_state.get("autoDisableReason"))
    cutover_state["lastCutoverAt"] = coerce_text(cutover_state.get("lastCutoverAt"))
    cutover_enabled = coerce_bool(cutover_state.get("enabled"))
    if cutover_state["autoDisabled"]:
        cutover_state["gateState"] = "auto_disabled"
    elif cutover_enabled and coerce_text(cutover_state.get("activeWideningFamily")):
        cutover_state["gateState"] = "cutover_collecting"
    elif cutover_enabled and bool(cutover_state.get("qualifiedFamilies")):
        cutover_state["gateState"] = "cutover_ready_to_widen"
    elif cutover_enabled:
        cutover_state["gateState"] = "cutover_collecting"
    else:
        cutover_state["gateState"] = "disabled"
    if is_synthetic_session_key(((state.get("latestMainTransportPolicy") or {}) if isinstance(state.get("latestMainTransportPolicy"), dict) else {}).get("sessionKey")):
        state["latestMainTransportPolicy"] = {}
    if is_synthetic_session_key(((state.get("latestMainTransportObservation") or {}) if isinstance(state.get("latestMainTransportObservation"), dict) else {}).get("sessionKey")):
        state["latestMainTransportObservation"] = {}
    if is_synthetic_session_key(((state.get("latestMainTransportRotation") or {}) if isinstance(state.get("latestMainTransportRotation"), dict) else {}).get("sessionKey")):
        state["latestMainTransportRotation"] = {}
    state["statePath"] = str(SDK_RUNTIME_STATE_REL)
    state["eventsPath"] = str(SDK_RUNTIME_EVENTS_REL)
    _rebuild_summary(state)
    return state


def load_sdk_runtime_state(workspace: pathlib.Path) -> dict[str, Any]:
    return merge_sdk_runtime_state(
        read_json(workspace / SDK_RUNTIME_STATE_REL, {}),
        load_runtime_config(workspace),
    )


def sdk_runtime_summary(state: dict[str, Any] | None) -> dict[str, Any]:
    item = state if isinstance(state, dict) else default_sdk_runtime_state()
    return {
        "latestMainTransportPolicy": item.get("latestMainTransportPolicy")
        if isinstance(item.get("latestMainTransportPolicy"), dict)
        else {},
        "latestMainTransportObservation": item.get("latestMainTransportObservation")
        if isinstance(item.get("latestMainTransportObservation"), dict)
        else {},
        "latestMainTransportRotation": item.get("latestMainTransportRotation")
        if isinstance(item.get("latestMainTransportRotation"), dict)
        else {},
        "mainTransportArchives": item.get("mainTransportArchives")
        if isinstance(item.get("mainTransportArchives"), list)
        else [],
        "gatewayFitState": item.get("gatewayFitState") if isinstance(item.get("gatewayFitState"), dict) else {},
        "gatewayHandshakeState": item.get("gatewayHandshakeState")
        if isinstance(item.get("gatewayHandshakeState"), dict)
        else {},
        "backvoiceConsultShadowState": item.get("backvoiceConsultShadowState")
        if isinstance(item.get("backvoiceConsultShadowState"), dict)
        else {},
        "backvoiceConsultCutoverState": item.get("backvoiceConsultCutoverState")
        if isinstance(item.get("backvoiceConsultCutoverState"), dict)
        else {},
        "summary": coerce_text(item.get("summary")),
        "updatedAt": coerce_text(item.get("lastUpdatedAt")),
    }


def _rebuild_summary(state: dict[str, Any]) -> None:
    latest_policy = state.get("latestMainTransportPolicy") if isinstance(state.get("latestMainTransportPolicy"), dict) else {}
    latest_observation = state.get("latestMainTransportObservation") if isinstance(state.get("latestMainTransportObservation"), dict) else {}
    latest_rotation = state.get("latestMainTransportRotation") if isinstance(state.get("latestMainTransportRotation"), dict) else {}
    parts: list[str] = []
    if latest_policy:
        parts.append(
            "main transport policy %s/%s"
            % (
                coerce_text(latest_policy.get("sessionMode")) or "unknown",
                coerce_text(latest_policy.get("contextProfile")) or "unknown",
            )
        )
    if latest_observation:
        parts.append(
            "latest observed input=%s cacheRead=%s"
            % (
                max(0, coerce_int(latest_observation.get("observedInputTokens"))),
                max(0, coerce_int(latest_observation.get("observedCacheRead"))),
            )
        )
    if latest_rotation:
        parts.append(
            "latest rotation %s -> %s"
            % (
                coerce_text(latest_rotation.get("preRotationTransportSessionId")) or "unknown",
                coerce_text(latest_rotation.get("postRotationTransportSessionId")) or "unknown",
            )
        )
    gateway_fit = state.get("gatewayFitState") if isinstance(state.get("gatewayFitState"), dict) else {}
    fit_summary = coerce_text(gateway_fit.get("summary"))
    if fit_summary:
        parts.append(fit_summary)
    gateway_handshake = state.get("gatewayHandshakeState") if isinstance(state.get("gatewayHandshakeState"), dict) else {}
    handshake_summary = coerce_text(gateway_handshake.get("summary"))
    if handshake_summary:
        parts.append(handshake_summary)
    backvoice_shadow = state.get("backvoiceConsultShadowState") if isinstance(state.get("backvoiceConsultShadowState"), dict) else {}
    shadow_summary = coerce_text(backvoice_shadow.get("summary"))
    if shadow_summary:
        parts.append(shadow_summary)
    backvoice_cutover = state.get("backvoiceConsultCutoverState") if isinstance(state.get("backvoiceConsultCutoverState"), dict) else {}
    cutover_summary = coerce_text(backvoice_cutover.get("summary"))
    if cutover_summary:
        parts.append(cutover_summary)
    state["summary"] = normalize_preview(
        " / ".join(parts) or "SDK runtime is configured; no main transport decisions recorded yet.",
        220,
    )


def write_sdk_runtime_state(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    state = merge_sdk_runtime_state(payload, load_runtime_config(workspace))
    write_json(workspace / SDK_RUNTIME_STATE_REL, state)
    return state


def scrub_synthetic_transport_events(workspace: pathlib.Path) -> dict[str, Any]:
    events_path = workspace / SDK_RUNTIME_EVENTS_REL
    if not events_path.exists():
        return {
            "removedCount": 0,
            "keptCount": 0,
            "archivePath": "",
            "removedSessionKeys": [],
        }
    original_lines = events_path.read_text(encoding="utf-8").splitlines()
    kept_lines: list[str] = []
    removed_events: list[dict[str, Any]] = []
    removed_session_keys: list[str] = []
    for raw_line in original_lines:
        text = raw_line.strip()
        if not text:
            continue
        try:
            payload = json.loads(text)
        except Exception:
            kept_lines.append(raw_line)
            continue
        if is_synthetic_transport_event(payload):
            removed_events.append(payload)
            session_key = coerce_text(payload.get("sessionKey"))
            if session_key and session_key not in removed_session_keys:
                removed_session_keys.append(session_key)
            continue
        kept_lines.append(raw_line)
    archive_path = ""
    if removed_events:
        archive_name = "synthetic-transport-%s.jsonl" % now_iso().replace(":", "").replace("-", "")
        archive_path_obj = workspace / SDK_RUNTIME_EVENTS_ARCHIVE_DIR_REL / archive_name
        write_jsonl_lines(
            archive_path_obj,
            [json.dumps(item, ensure_ascii=True) for item in removed_events],
        )
        archive_path = str(archive_path_obj)
        write_jsonl_lines(events_path, kept_lines)
    return {
        "removedCount": len(removed_events),
        "keptCount": len(kept_lines),
        "archivePath": archive_path,
        "removedSessionKeys": removed_session_keys,
    }


def record_sdk_runtime_event(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    event = dict(payload if isinstance(payload, dict) else {})
    event["eventType"] = coerce_text(event.get("eventType")) or "sdk_runtime_event"
    event["createdAt"] = coerce_text(event.get("createdAt")) or now_iso()
    state = load_sdk_runtime_state(workspace)
    synthetic_session = is_synthetic_session_key(event.get("sessionKey"))
    if not is_synthetic_transport_event(event):
        append_jsonl(workspace / SDK_RUNTIME_EVENTS_REL, event)
    if event["eventType"] == "main_transport_policy" and not synthetic_session:
        state["latestMainTransportPolicy"] = event
    elif event["eventType"] == "main_transport_observation" and not synthetic_session:
        state["latestMainTransportObservation"] = event
    elif event["eventType"] == "main_transport_rotation" and not synthetic_session:
        state["latestMainTransportRotation"] = event
        archive = event.get("archive") if isinstance(event.get("archive"), dict) else {}
        if archive:
            archives = state.get("mainTransportArchives") if isinstance(state.get("mainTransportArchives"), list) else []
            archives.append(archive)
            state["mainTransportArchives"] = [dict(item) for item in archives if isinstance(item, dict)][-ARCHIVE_LIMIT:]
    elif event["eventType"] == "gateway_fit_evaluated":
        gateway_fit = state.get("gatewayFitState") if isinstance(state.get("gatewayFitState"), dict) else {}
        gateway_fit.update(
            {
                "candidate": coerce_text(event.get("candidate")) or coerce_text(gateway_fit.get("candidate")) or "none",
                "useLiteLLM": coerce_bool(event.get("useLiteLLM")),
                "fitPassed": coerce_bool(event.get("fitPassed")),
                "requiredDistinctAuth": coerce_bool(event.get("requiredDistinctAuth", True)),
                "mainAuthFingerprint": coerce_text(event.get("mainAuthFingerprint")),
                "backvoiceAuthFingerprint": coerce_text(event.get("backvoiceAuthFingerprint")),
                "mainAuthProfileRef": coerce_text(event.get("mainAuthProfileRef")),
                "backvoiceAuthProfileRef": coerce_text(event.get("backvoiceAuthProfileRef")),
                "reasons": [coerce_text(item) for item in event.get("reasons", [])]
                if isinstance(event.get("reasons"), list)
                else [],
                "litellmRejectedReasons": [coerce_text(item) for item in event.get("litellmRejectedReasons", [])]
                if isinstance(event.get("litellmRejectedReasons"), list)
                else [],
                "evaluatedAt": coerce_text(event.get("evaluatedAt")) or event["createdAt"],
                "summary": coerce_text(event.get("summary")),
            }
        )
        state["gatewayFitState"] = gateway_fit
    elif event["eventType"] == "gateway_handshake_recorded":
        gateway_handshake = (
            state.get("gatewayHandshakeState") if isinstance(state.get("gatewayHandshakeState"), dict) else {}
        )
        lane = coerce_text(event.get("lane")).lower()
        lane_key = "backvoiceHandshake" if lane == "backvoice" else "mainHandshake"
        gateway_handshake.update(
            {
                "gatewayMode": coerce_text(event.get("gatewayMode")) or coerce_text(gateway_handshake.get("gatewayMode")) or "none",
                "gatewayBaseUrl": coerce_text(event.get("gatewayBaseUrl"))
                or coerce_text(gateway_handshake.get("gatewayBaseUrl")),
                "updatedAt": event["createdAt"],
                "summary": coerce_text(event.get("summary")),
            }
        )
        gateway_handshake[lane_key] = {
            "status": coerce_text(event.get("status")),
            "modelAlias": coerce_text(event.get("modelAlias")),
            "requestId": coerce_text(event.get("requestId")),
            "traceId": coerce_text(event.get("traceId")),
            "latencyMs": max(0, coerce_int(event.get("latencyMs"))),
            "authProfileRef": coerce_text(event.get("authProfileRef")),
            "accountFingerprint": coerce_text(event.get("accountFingerprint")),
            "syntheticHidden": coerce_bool(event.get("syntheticHidden")),
            "summary": coerce_text(event.get("laneSummary")),
            "createdAt": event["createdAt"],
        }
        state["gatewayHandshakeState"] = gateway_handshake
    elif event["eventType"] == "backvoice_consult_shadow_configured":
        shadow_state = state.get("backvoiceConsultShadowState") if isinstance(state.get("backvoiceConsultShadowState"), dict) else {}
        shadow_state.update(
            {
                "enabled": coerce_bool(event.get("enabled")),
                "scope": coerce_text(event.get("scope")) or coerce_text(shadow_state.get("scope")) or "ordinary_turn",
                "mode": coerce_text(event.get("mode")) or coerce_text(shadow_state.get("mode")) or "inline_bounded",
                "activePathRef": coerce_text(event.get("activePathRef")) or coerce_text(shadow_state.get("activePathRef")) or "consult_backvoice_via_worker",
                "shadowPathRef": coerce_text(event.get("shadowPathRef")) or coerce_text(shadow_state.get("shadowPathRef")) or "me_anna_sdk_gateway.call_backvoice_lane",
                "sessionScopeMode": coerce_text(event.get("sessionScopeMode")) or coerce_text(shadow_state.get("sessionScopeMode")) or "preferred_operator_surface",
                "consultClassAllowlist": coerce_string_list(event.get("consultClassAllowlist")) or coerce_string_list(shadow_state.get("consultClassAllowlist")) or ["self_identity"],
                "sampleGoal": max(1, coerce_int(event.get("sampleGoal"), coerce_int(shadow_state.get("sampleGoal"), 10))),
                "sampleCooldownMinutes": max(0, coerce_int(event.get("sampleCooldownMinutes"), coerce_int(shadow_state.get("sampleCooldownMinutes"), 1))),
                "comparisonClassDefault": normalize_shadow_comparison_class(
                    event.get("comparisonClassDefault") or shadow_state.get("comparisonClassDefault")
                ),
                "timeoutSeconds": max(5, coerce_int(event.get("timeoutSeconds"), coerce_int(shadow_state.get("timeoutSeconds"), 10))),
                "consecutiveLiveFailureCount": max(0, coerce_int(event.get("consecutiveLiveFailureCount"), coerce_int(shadow_state.get("consecutiveLiveFailureCount"), 0))),
                "autoDisabled": coerce_bool(event.get("autoDisabled", shadow_state.get("autoDisabled"))),
                "autoDisabledAt": coerce_text(event.get("autoDisabledAt")) or ("" if not coerce_bool(event.get("autoDisabled", shadow_state.get("autoDisabled"))) else coerce_text(shadow_state.get("autoDisabledAt"))),
                "autoDisableReason": coerce_text(event.get("autoDisableReason")) or ("" if not coerce_bool(event.get("autoDisabled", shadow_state.get("autoDisabled"))) else coerce_text(shadow_state.get("autoDisableReason"))),
                "gateState": normalize_shadow_gate_state(
                    event.get("gateState"),
                    enabled=coerce_bool(event.get("enabled")),
                    auto_disabled=coerce_bool(event.get("autoDisabled", shadow_state.get("autoDisabled"))),
                    sample_goal_reached=max(0, coerce_int(shadow_state.get("liveCleanComparisonCount")))
                    >= max(1, coerce_int(event.get("sampleGoal"), coerce_int(shadow_state.get("sampleGoal"), 10))),
                ),
                "updatedAt": event["createdAt"],
                "summary": coerce_text(event.get("summary")) or coerce_text(shadow_state.get("summary")),
            }
        )
        state["backvoiceConsultShadowState"] = shadow_state
    elif event["eventType"] == "backvoice_consult_shadow_compared":
        shadow_state = state.get("backvoiceConsultShadowState") if isinstance(state.get("backvoiceConsultShadowState"), dict) else {}
        sample_goal = max(1, coerce_int(shadow_state.get("sampleGoal"), 10))
        sample_cooldown_minutes = max(0, coerce_int(shadow_state.get("sampleCooldownMinutes"), 1))
        latest_comparison = normalize_shadow_comparison_payload(
            event.get("comparison"),
            sample_cooldown_minutes=sample_cooldown_minutes,
            gate_state=coerce_text(shadow_state.get("gateState")),
        )
        mismatch = bool(event.get("mismatch"))
        visible_leak = bool(latest_comparison.get("visibleLeak"))
        artifact_leak = bool(latest_comparison.get("artifactLeak"))
        residue = bool(latest_comparison.get("sessionResidueObserved"))
        comparison_count = max(0, coerce_int(shadow_state.get("comparisonCount"))) + 1
        comparison_class = normalize_shadow_comparison_class(latest_comparison.get("comparisonClass"), latest_comparison.get("sessionKey"))
        live_comparison_count = max(0, coerce_int(shadow_state.get("liveComparisonCount"))) + (1 if comparison_class == "live_shadow" else 0)
        clean_live_sample = comparison_class == "live_shadow" and not mismatch and coerce_text(latest_comparison.get("shadowStatus")).upper() == "PASS"
        live_clean_count = max(0, coerce_int(shadow_state.get("liveCleanComparisonCount"))) + (1 if clean_live_sample else 0)
        local_proof_count = max(0, coerce_int(shadow_state.get("localProofComparisonCount"))) + (1 if comparison_class == "local_proof" else 0)
        prior_failures = max(0, coerce_int(shadow_state.get("consecutiveLiveFailureCount")))
        live_failure = comparison_class == "live_shadow" and mismatch
        consecutive_live_failures = 0 if clean_live_sample else (prior_failures + 1 if live_failure else prior_failures)
        auto_disabled = coerce_bool(shadow_state.get("autoDisabled"))
        auto_disabled_at = coerce_text(shadow_state.get("autoDisabledAt"))
        auto_disable_reason = coerce_text(shadow_state.get("autoDisableReason"))
        gate_state = normalize_shadow_gate_state(
            shadow_state.get("gateState"),
            enabled=coerce_bool(shadow_state.get("enabled")),
            auto_disabled=auto_disabled,
            sample_goal_reached=live_clean_count >= sample_goal,
        )
        enabled = coerce_bool(shadow_state.get("enabled"))
        if comparison_class == "live_shadow" and visible_leak:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "visible_leak"
            gate_state = "auto_disabled"
        elif comparison_class == "live_shadow" and artifact_leak:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "artifact_leak"
            gate_state = "auto_disabled"
        elif comparison_class == "live_shadow" and residue:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "session_residue"
            gate_state = "auto_disabled"
        elif comparison_class == "live_shadow" and consecutive_live_failures >= 3:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "consecutive_live_failures"
            gate_state = "auto_disabled"
        elif comparison_class == "live_shadow" and live_clean_count >= sample_goal:
            enabled = False
            gate_state = "ready_for_sdk_2c"
        elif enabled:
            gate_state = "collecting"
        else:
            gate_state = normalize_shadow_gate_state(
                gate_state,
                enabled=enabled,
                auto_disabled=auto_disabled,
                sample_goal_reached=live_clean_count >= sample_goal,
            )
        shadow_state.update(
            {
                "enabled": enabled,
                "scope": coerce_text(shadow_state.get("scope")) or "ordinary_turn",
                "mode": coerce_text(shadow_state.get("mode")) or "inline_bounded",
                "activePathRef": coerce_text(shadow_state.get("activePathRef")) or "consult_backvoice_via_worker",
                "shadowPathRef": coerce_text(shadow_state.get("shadowPathRef")) or "me_anna_sdk_gateway.call_backvoice_lane",
                "sessionScopeMode": coerce_text(shadow_state.get("sessionScopeMode")) or "preferred_operator_surface",
                "consultClassAllowlist": coerce_string_list(shadow_state.get("consultClassAllowlist")) or ["self_identity"],
                "sampleGoal": sample_goal,
                "sampleCooldownMinutes": sample_cooldown_minutes,
                "comparisonClassDefault": normalize_shadow_comparison_class(shadow_state.get("comparisonClassDefault")),
                "timeoutSeconds": max(5, coerce_int(shadow_state.get("timeoutSeconds"), 10)),
                "latestComparison": latest_comparison,
                "latestPassingComparison": latest_comparison
                if not mismatch and coerce_text(latest_comparison.get("shadowStatus")).upper() == "PASS"
                else shadow_state.get("latestPassingComparison") if isinstance(shadow_state.get("latestPassingComparison"), dict) else {},
                "comparisonCount": comparison_count,
                "mismatchCount": max(0, coerce_int(shadow_state.get("mismatchCount"))) + (1 if mismatch else 0),
                "visibleLeakCount": max(0, coerce_int(shadow_state.get("visibleLeakCount"))) + (1 if visible_leak else 0),
                "artifactLeakCount": max(0, coerce_int(shadow_state.get("artifactLeakCount"))) + (1 if artifact_leak else 0),
                "residueCount": max(0, coerce_int(shadow_state.get("residueCount"))) + (1 if residue else 0),
                "liveComparisonCount": live_comparison_count,
                "liveCleanComparisonCount": live_clean_count,
                "localProofComparisonCount": local_proof_count,
                "consecutiveLiveFailureCount": consecutive_live_failures,
                "autoDisabled": auto_disabled,
                "autoDisabledAt": auto_disabled_at,
                "autoDisableReason": auto_disable_reason,
                "gateState": gate_state,
                "lastLiveComparisonAt": event["createdAt"]
                if comparison_class == "live_shadow"
                else coerce_text(shadow_state.get("lastLiveComparisonAt")),
                "updatedAt": event["createdAt"],
                "summary": coerce_text(event.get("summary"))
                or normalize_preview(
                    "backvoice SDK shadow %s live=%s/%s total=%s mismatches=%s visibleLeaks=%s artifactLeaks=%s residues=%s"
                    % (
                        gate_state,
                        live_clean_count,
                        sample_goal,
                        comparison_count,
                        max(0, coerce_int(shadow_state.get("mismatchCount"))) + (1 if mismatch else 0),
                        max(0, coerce_int(shadow_state.get("visibleLeakCount"))) + (1 if visible_leak else 0),
                        max(0, coerce_int(shadow_state.get("artifactLeakCount"))) + (1 if artifact_leak else 0),
                        max(0, coerce_int(shadow_state.get("residueCount"))) + (1 if residue else 0),
                    ),
                    220,
                ),
            }
        )
        state["backvoiceConsultShadowState"] = shadow_state
    elif event["eventType"] == "backvoice_consult_cutover_configured":
        cutover_state = state.get("backvoiceConsultCutoverState") if isinstance(state.get("backvoiceConsultCutoverState"), dict) else {}
        enabled = coerce_bool(event.get("enabled"))
        audit_sample_goal = max(1, coerce_int(event.get("auditSampleGoal"), coerce_int(cutover_state.get("auditSampleGoal"), 10)))
        auto_disabled = coerce_bool(event.get("autoDisabled", False))
        family_states = normalize_cutover_family_states(
            event.get("familyStates") if isinstance(event.get("familyStates"), dict) else cutover_state.get("familyStates"),
            default_audit_sample_goal=audit_sample_goal,
        )
        if not family_states:
            family_states["self_identity"] = normalize_cutover_family_state(
                "self_identity",
                {},
                default_audit_sample_goal=audit_sample_goal,
            )
        qualified_families = dedupe_cutover_consult_classes(
            coerce_string_list(event.get("qualifiedFamilies"), max_items=12)
            or coerce_string_list(cutover_state.get("qualifiedFamilies"), max_items=12)
            or [key for key, item in family_states.items() if coerce_text((item or {}).get("gateState")) == "qualified"]
        )
        active_widening_family = canonicalize_cutover_consult_class(event.get("activeWideningFamily"))
        if active_widening_family and active_widening_family not in family_states:
            family_states[active_widening_family] = normalize_cutover_family_state(
                active_widening_family,
                {},
                default_audit_sample_goal=audit_sample_goal,
            )
        if active_widening_family in qualified_families:
            active_widening_family = ""
        consult_class_allowlist = dedupe_cutover_consult_classes(
            normalize_cutover_consult_class_allowlist(event.get("consultClassAllowlist"))
            or normalize_cutover_consult_class_allowlist(cutover_state.get("consultClassAllowlist"))
            or ["self_identity"]
            + qualified_families
            + ([active_widening_family] if active_widening_family else [])
        )
        if enabled and active_widening_family:
            gate_state = "cutover_collecting"
        elif enabled and qualified_families:
            gate_state = "cutover_ready_to_widen"
        elif enabled:
            gate_state = "cutover_collecting"
        elif auto_disabled:
            gate_state = "auto_disabled"
        else:
            gate_state = "disabled"
        cutover_state.update(
            {
                "enabled": enabled,
                "scope": coerce_text(event.get("scope")) or coerce_text(cutover_state.get("scope")) or "ordinary_turn",
                "sessionScopeMode": coerce_text(event.get("sessionScopeMode")) or coerce_text(cutover_state.get("sessionScopeMode")) or "preferred_operator_surface",
                "consultClassAllowlist": consult_class_allowlist,
                "qualifiedFamilies": qualified_families,
                "activeWideningFamily": active_widening_family,
                "familyStates": family_states,
                "activePathRef": coerce_text(event.get("activePathRef")) or coerce_text(cutover_state.get("activePathRef")) or "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": coerce_text(event.get("fallbackPathRef")) or coerce_text(cutover_state.get("fallbackPathRef")) or "consult_backvoice_via_worker",
                "auditMode": coerce_text(event.get("auditMode")) if coerce_text(event.get("auditMode")) in CUTOVER_AUDIT_MODES else coerce_text(cutover_state.get("auditMode")) or "sync_first_10_turns",
                "timeoutSeconds": max(5, coerce_int(event.get("timeoutSeconds"), coerce_int(cutover_state.get("timeoutSeconds"), 10))),
                "auditSampleGoal": audit_sample_goal,
                "consecutivePrimaryFailureCount": max(0, coerce_int(event.get("consecutivePrimaryFailureCount"), coerce_int(cutover_state.get("consecutivePrimaryFailureCount"), 0))),
                "autoDisabled": auto_disabled,
                "autoDisabledAt": coerce_text(event.get("autoDisabledAt")) or ("" if not auto_disabled else coerce_text(cutover_state.get("autoDisabledAt"))),
                "autoDisableReason": coerce_text(event.get("autoDisableReason")) or ("" if not auto_disabled else coerce_text(cutover_state.get("autoDisableReason"))),
                "gateState": gate_state,
                "updatedAt": event["createdAt"],
                "summary": coerce_text(event.get("summary")) or coerce_text(cutover_state.get("summary")),
            }
        )
        state["backvoiceConsultCutoverState"] = cutover_state
    elif event["eventType"] == "backvoice_consult_cutover_attempted":
        cutover_state = state.get("backvoiceConsultCutoverState") if isinstance(state.get("backvoiceConsultCutoverState"), dict) else {}
        attempt = normalize_cutover_attempt_payload(
            {**(event.get("attempt") if isinstance(event.get("attempt"), dict) else {}), "createdAt": event["createdAt"]},
            gate_state=coerce_text(cutover_state.get("gateState")),
        )
        attempt_consult_class = canonicalize_cutover_consult_class(attempt.get("consultClass")) or "self_identity"
        family_states = normalize_cutover_family_states(
            cutover_state.get("familyStates"),
            default_audit_sample_goal=max(1, coerce_int(cutover_state.get("auditSampleGoal"), 10)),
        )
        family_state = normalize_cutover_family_state(
            attempt_consult_class,
            family_states.get(attempt_consult_class),
            default_audit_sample_goal=max(1, coerce_int(cutover_state.get("auditSampleGoal"), 10)),
        )
        family_states[attempt_consult_class] = family_state
        enabled = coerce_bool(cutover_state.get("enabled"))
        primary_winner_used = coerce_bool(attempt.get("primaryWinnerUsed"))
        fallback_used = coerce_bool(attempt.get("fallbackUsed"))
        audit_ran = coerce_bool(attempt.get("auditRan"))
        audit_status = coerce_text(attempt.get("auditStatus")).upper()
        visible_leak = coerce_bool(attempt.get("visibleLeak"))
        artifact_leak = coerce_bool(attempt.get("artifactLeak"))
        residue = coerce_bool(attempt.get("sessionResidueObserved"))
        response_shape_match = coerce_bool(attempt.get("responseShapeMatch"))
        cutover_turn_count = max(0, coerce_int(cutover_state.get("cutoverTurnCount"))) + 1
        fallback_count = max(0, coerce_int(cutover_state.get("fallbackCount"))) + (1 if fallback_used else 0)
        audit_mismatch_count = max(0, coerce_int(cutover_state.get("auditMismatchCount"))) + (1 if audit_ran and (audit_status != "PASS" or not response_shape_match) else 0)
        audit_visible_leak_count = max(0, coerce_int(cutover_state.get("auditVisibleLeakCount"))) + (1 if audit_ran and visible_leak else 0)
        audit_artifact_leak_count = max(0, coerce_int(cutover_state.get("auditArtifactLeakCount"))) + (1 if audit_ran and artifact_leak else 0)
        audit_residue_count = max(0, coerce_int(cutover_state.get("auditResidueCount"))) + (1 if audit_ran and residue else 0)
        consecutive_primary_failures = 0 if primary_winner_used else max(0, coerce_int(cutover_state.get("consecutivePrimaryFailureCount"))) + 1
        clean_cutover_turn = coerce_bool(event.get("cleanCutoverTurn"))
        clean_cutover_turn_count = max(0, coerce_int(cutover_state.get("cleanCutoverTurnCount"))) + (1 if clean_cutover_turn else 0)
        audit_sample_goal = max(1, coerce_int(cutover_state.get("auditSampleGoal"), 10))
        auto_disabled = coerce_bool(cutover_state.get("autoDisabled"))
        auto_disabled_at = coerce_text(cutover_state.get("autoDisabledAt"))
        auto_disable_reason = coerce_text(cutover_state.get("autoDisableReason"))
        qualified_families = dedupe_cutover_consult_classes(
            coerce_string_list(cutover_state.get("qualifiedFamilies"), max_items=12)
            + [key for key, item in family_states.items() if coerce_text((item or {}).get("gateState")) == "qualified"]
        )
        active_widening_family = canonicalize_cutover_consult_class(cutover_state.get("activeWideningFamily"))
        family_cutover_turn_count = max(0, coerce_int(family_state.get("cutoverTurnCount"))) + 1
        family_fallback_count = max(0, coerce_int(family_state.get("fallbackCount"))) + (1 if fallback_used else 0)
        family_audit_mismatch_count = max(0, coerce_int(family_state.get("auditMismatchCount"))) + (1 if audit_ran and (audit_status != "PASS" or not response_shape_match) else 0)
        family_audit_visible_leak_count = max(0, coerce_int(family_state.get("auditVisibleLeakCount"))) + (1 if audit_ran and visible_leak else 0)
        family_audit_artifact_leak_count = max(0, coerce_int(family_state.get("auditArtifactLeakCount"))) + (1 if audit_ran and artifact_leak else 0)
        family_audit_residue_count = max(0, coerce_int(family_state.get("auditResidueCount"))) + (1 if audit_ran and residue else 0)
        family_audit_sample_goal = max(1, coerce_int(family_state.get("auditSampleGoal"), audit_sample_goal))
        family_clean_cutover_turn_count = max(0, coerce_int(family_state.get("cleanCutoverTurnCount"))) + (1 if clean_cutover_turn else 0)
        family_consecutive_primary_failures = max(0, coerce_int(family_state.get("consecutivePrimaryFailureCount")))
        if attempt_consult_class == active_widening_family:
            family_consecutive_primary_failures = 0 if primary_winner_used else family_consecutive_primary_failures + 1
        family_auto_disabled = coerce_bool(family_state.get("autoDisabled"))
        family_auto_disabled_at = coerce_text(family_state.get("autoDisabledAt"))
        family_auto_disable_reason = coerce_text(family_state.get("autoDisableReason"))
        family_gate_state = coerce_text(family_state.get("gateState")).lower() or "collecting"
        if visible_leak:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "visible_leak"
            family_auto_disabled = True
            family_auto_disabled_at = event["createdAt"]
            family_auto_disable_reason = "visible_leak"
            family_gate_state = "auto_disabled"
        elif artifact_leak:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "artifact_leak"
            family_auto_disabled = True
            family_auto_disabled_at = event["createdAt"]
            family_auto_disable_reason = "artifact_leak"
            family_gate_state = "auto_disabled"
        elif residue:
            enabled = False
            auto_disabled = True
            auto_disabled_at = event["createdAt"]
            auto_disable_reason = "session_residue"
            family_auto_disabled = True
            family_auto_disabled_at = event["createdAt"]
            family_auto_disable_reason = "session_residue"
            family_gate_state = "auto_disabled"
        elif attempt_consult_class == active_widening_family and family_consecutive_primary_failures >= 3:
            family_auto_disabled = True
            family_auto_disabled_at = event["createdAt"]
            family_auto_disable_reason = "consecutive_primary_failures"
            family_gate_state = "auto_disabled"
            active_widening_family = ""
        elif family_clean_cutover_turn_count >= family_audit_sample_goal:
            family_gate_state = "qualified"
            if attempt_consult_class not in qualified_families:
                qualified_families.append(attempt_consult_class)
            if attempt_consult_class == active_widening_family:
                active_widening_family = ""
        elif attempt_consult_class == active_widening_family:
            family_gate_state = "collecting"
        elif attempt_consult_class in qualified_families:
            family_gate_state = "qualified"

        consult_class_allowlist = dedupe_cutover_consult_classes(
            normalize_cutover_consult_class_allowlist(cutover_state.get("consultClassAllowlist"))
            or ["self_identity"]
        )
        if family_auto_disabled and attempt_consult_class in consult_class_allowlist and attempt_consult_class != "self_identity":
            consult_class_allowlist = [item for item in consult_class_allowlist if item != attempt_consult_class]
        consult_class_allowlist = dedupe_cutover_consult_classes(
            consult_class_allowlist + qualified_families + ([active_widening_family] if active_widening_family else [])
        )

        family_states[attempt_consult_class] = {
            **family_state,
            "consultClass": attempt_consult_class,
            "gateState": family_gate_state,
            "auditSampleGoal": family_audit_sample_goal,
            "cutoverTurnCount": family_cutover_turn_count,
            "cleanCutoverTurnCount": family_clean_cutover_turn_count,
            "fallbackCount": family_fallback_count,
            "auditMismatchCount": family_audit_mismatch_count,
            "auditVisibleLeakCount": family_audit_visible_leak_count,
            "auditArtifactLeakCount": family_audit_artifact_leak_count,
            "auditResidueCount": family_audit_residue_count,
            "consecutivePrimaryFailureCount": family_consecutive_primary_failures,
            "latestAttempt": attempt,
            "latestPassingAttempt": attempt
            if clean_cutover_turn
            else family_state.get("latestPassingAttempt") if isinstance(family_state.get("latestPassingAttempt"), dict) else {},
            "autoDisabled": family_auto_disabled,
            "autoDisabledAt": family_auto_disabled_at,
            "autoDisableReason": family_auto_disable_reason,
            "updatedAt": event["createdAt"],
            "summary": coerce_text(event.get("summary"))
            or normalize_preview(
                "backvoice SDK %s family=%s clean=%s/%s cutovers=%s fallbacks=%s"
                % (
                    family_gate_state,
                    attempt_consult_class,
                    family_clean_cutover_turn_count,
                    family_audit_sample_goal,
                    family_cutover_turn_count,
                    family_fallback_count,
                ),
                220,
            ),
        }

        if auto_disabled:
            gate_state = "auto_disabled"
            enabled = False
        elif enabled and active_widening_family:
            gate_state = "cutover_collecting"
        elif enabled and qualified_families:
            gate_state = "cutover_ready_to_widen"
        elif enabled:
            gate_state = "cutover_collecting"
        else:
            gate_state = "disabled"
        cutover_state.update(
            {
                "enabled": enabled,
                "scope": coerce_text(cutover_state.get("scope")) or "ordinary_turn",
                "sessionScopeMode": coerce_text(cutover_state.get("sessionScopeMode")) or "preferred_operator_surface",
                "consultClassAllowlist": consult_class_allowlist,
                "qualifiedFamilies": qualified_families,
                "activeWideningFamily": active_widening_family,
                "familyStates": family_states,
                "activePathRef": coerce_text(cutover_state.get("activePathRef")) or "me_anna_sdk_gateway.call_backvoice_lane",
                "fallbackPathRef": coerce_text(cutover_state.get("fallbackPathRef")) or "consult_backvoice_via_worker",
                "auditMode": coerce_text(cutover_state.get("auditMode")) if coerce_text(cutover_state.get("auditMode")) in CUTOVER_AUDIT_MODES else "sync_first_10_turns",
                "timeoutSeconds": max(5, coerce_int(cutover_state.get("timeoutSeconds"), 10)),
                "auditSampleGoal": audit_sample_goal,
                "cutoverTurnCount": cutover_turn_count,
                "cleanCutoverTurnCount": clean_cutover_turn_count,
                "fallbackCount": fallback_count,
                "auditMismatchCount": audit_mismatch_count,
                "auditVisibleLeakCount": audit_visible_leak_count,
                "auditArtifactLeakCount": audit_artifact_leak_count,
                "auditResidueCount": audit_residue_count,
                "consecutivePrimaryFailureCount": consecutive_primary_failures,
                "autoDisabled": auto_disabled,
                "autoDisabledAt": auto_disabled_at,
                "autoDisableReason": auto_disable_reason,
                "gateState": gate_state,
                "latestAttempt": attempt,
                "latestPassingAttempt": attempt
                if clean_cutover_turn
                else cutover_state.get("latestPassingAttempt") if isinstance(cutover_state.get("latestPassingAttempt"), dict) else {},
                "lastCutoverAt": event["createdAt"],
                "updatedAt": event["createdAt"],
                "summary": coerce_text(event.get("summary"))
                or normalize_preview(
                    "backvoice SDK cutover %s clean=%s/%s cutovers=%s fallbacks=%s auditMismatches=%s"
                    % (
                        gate_state,
                        clean_cutover_turn_count,
                        audit_sample_goal,
                        cutover_turn_count,
                        fallback_count,
                        audit_mismatch_count,
                    ),
                    220,
                ),
            }
        )
        state["backvoiceConsultCutoverState"] = cutover_state
    _rebuild_summary(state)
    state["lastUpdatedAt"] = event["createdAt"]
    write_json(workspace / SDK_RUNTIME_STATE_REL, state)
    return {"event": event, "state": state}


def record_gateway_fit_state(
    workspace: pathlib.Path,
    *,
    candidate: str,
    fit_passed: bool,
    required_distinct_auth: bool,
    main_auth_fingerprint: str,
    backvoice_auth_fingerprint: str,
    main_auth_profile_ref: str,
    backvoice_auth_profile_ref: str,
    reasons: list[str],
    summary: str,
    use_litellm: bool,
    litellm_rejected_reasons: list[str] | None = None,
) -> dict[str, Any]:
    return record_sdk_runtime_event(
        workspace,
        {
            "eventType": "gateway_fit_evaluated",
            "candidate": candidate,
            "fitPassed": fit_passed,
            "requiredDistinctAuth": required_distinct_auth,
            "mainAuthFingerprint": main_auth_fingerprint,
            "backvoiceAuthFingerprint": backvoice_auth_fingerprint,
            "mainAuthProfileRef": main_auth_profile_ref,
            "backvoiceAuthProfileRef": backvoice_auth_profile_ref,
            "reasons": reasons,
            "summary": summary,
            "useLiteLLM": use_litellm,
            "litellmRejectedReasons": litellm_rejected_reasons or [],
            "evaluatedAt": now_iso(),
        },
    )


def record_gateway_handshake_state(
    workspace: pathlib.Path,
    *,
    gateway_mode: str,
    gateway_base_url: str,
    lane: str,
    status: str,
    model_alias: str,
    request_id: str,
    trace_id: str,
    latency_ms: int,
    auth_profile_ref: str,
    account_fingerprint: str,
    synthetic_hidden: bool,
    lane_summary: str,
    summary: str,
) -> dict[str, Any]:
    return record_sdk_runtime_event(
        workspace,
        {
            "eventType": "gateway_handshake_recorded",
            "gatewayMode": gateway_mode,
            "gatewayBaseUrl": gateway_base_url,
            "lane": lane,
            "status": status,
            "modelAlias": model_alias,
            "requestId": request_id,
            "traceId": trace_id,
            "latencyMs": latency_ms,
            "authProfileRef": auth_profile_ref,
            "accountFingerprint": account_fingerprint,
            "syntheticHidden": synthetic_hidden,
            "laneSummary": lane_summary,
            "summary": summary,
        },
    )


def record_backvoice_consult_shadow_configuration(
    workspace: pathlib.Path,
    *,
    enabled: bool,
    timeout_seconds: int,
    summary: str,
    scope: str = "ordinary_turn",
    mode: str = "inline_bounded",
    active_path_ref: str = "consult_backvoice_via_worker",
    shadow_path_ref: str = "me_anna_sdk_gateway.call_backvoice_lane",
    session_scope_mode: str = "preferred_operator_surface",
    consult_class_allowlist: list[str] | None = None,
    sample_goal: int = 10,
    sample_cooldown_minutes: int = 5,
    comparison_class_default: str = "live_shadow",
    consecutive_live_failure_count: int = 0,
    auto_disabled: bool = False,
    auto_disabled_at: str = "",
    auto_disable_reason: str = "",
    gate_state: str = "disabled",
) -> dict[str, Any]:
    return record_sdk_runtime_event(
        workspace,
        {
            "eventType": "backvoice_consult_shadow_configured",
            "enabled": enabled,
            "timeoutSeconds": max(5, int(timeout_seconds or 10)),
            "scope": scope,
            "mode": mode,
            "activePathRef": active_path_ref,
            "shadowPathRef": shadow_path_ref,
            "sessionScopeMode": session_scope_mode,
            "consultClassAllowlist": consult_class_allowlist or ["self_identity"],
            "sampleGoal": max(1, int(sample_goal or 10)),
            "sampleCooldownMinutes": max(
                0,
                int(sample_cooldown_minutes if sample_cooldown_minutes is not None else 1),
            ),
            "comparisonClassDefault": comparison_class_default,
            "consecutiveLiveFailureCount": max(0, int(consecutive_live_failure_count or 0)),
            "autoDisabled": bool(auto_disabled),
            "autoDisabledAt": coerce_text(auto_disabled_at),
            "autoDisableReason": coerce_text(auto_disable_reason),
            "gateState": gate_state,
            "summary": summary,
        },
    )


def record_backvoice_consult_shadow_comparison(
    workspace: pathlib.Path,
    *,
    comparison: dict[str, Any],
    mismatch: bool,
    summary: str,
) -> dict[str, Any]:
    return record_sdk_runtime_event(
        workspace,
        {
            "eventType": "backvoice_consult_shadow_compared",
            "comparison": comparison if isinstance(comparison, dict) else {},
            "mismatch": bool(mismatch),
            "summary": summary,
        },
    )


def record_backvoice_consult_cutover_configuration(
    workspace: pathlib.Path,
    *,
    enabled: bool,
    timeout_seconds: int,
    summary: str,
    scope: str = "ordinary_turn",
    session_scope_mode: str = "preferred_operator_surface",
    consult_class_allowlist: list[str] | None = None,
    widening_family: str = "",
    qualified_families: list[str] | None = None,
    family_states: dict[str, Any] | None = None,
    active_path_ref: str = "me_anna_sdk_gateway.call_backvoice_lane",
    fallback_path_ref: str = "consult_backvoice_via_worker",
    audit_mode: str = "sync_first_10_turns",
    audit_sample_goal: int = 10,
    consecutive_primary_failure_count: int = 0,
    auto_disabled: bool = False,
    auto_disabled_at: str = "",
    auto_disable_reason: str = "",
    gate_state: str = "disabled",
) -> dict[str, Any]:
    return record_sdk_runtime_event(
        workspace,
        {
            "eventType": "backvoice_consult_cutover_configured",
            "enabled": enabled,
            "timeoutSeconds": max(5, int(timeout_seconds or 10)),
            "scope": scope,
            "sessionScopeMode": session_scope_mode,
            "consultClassAllowlist": consult_class_allowlist or ["self_identity"],
            "activeWideningFamily": canonicalize_cutover_consult_class(widening_family),
            "qualifiedFamilies": dedupe_cutover_consult_classes(qualified_families or []),
            "familyStates": family_states if isinstance(family_states, dict) else {},
            "activePathRef": active_path_ref,
            "fallbackPathRef": fallback_path_ref,
            "auditMode": audit_mode,
            "auditSampleGoal": max(1, int(audit_sample_goal or 10)),
            "consecutivePrimaryFailureCount": max(0, int(consecutive_primary_failure_count or 0)),
            "autoDisabled": bool(auto_disabled),
            "autoDisabledAt": coerce_text(auto_disabled_at),
            "autoDisableReason": coerce_text(auto_disable_reason),
            "gateState": gate_state,
            "summary": summary,
        },
    )


def record_backvoice_consult_cutover_attempt(
    workspace: pathlib.Path,
    *,
    attempt: dict[str, Any],
    clean_cutover_turn: bool,
    summary: str,
) -> dict[str, Any]:
    return record_sdk_runtime_event(
        workspace,
        {
            "eventType": "backvoice_consult_cutover_attempted",
            "attempt": attempt if isinstance(attempt, dict) else {},
            "cleanCutoverTurn": bool(clean_cutover_turn),
            "summary": summary,
        },
    )
