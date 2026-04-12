from __future__ import annotations

import uuid
from typing import Any

import me_anna_sdk_gateway
import me_anna_sdk_registry


CUTOVER_SCOPE = "ordinary_turn"
SESSION_SCOPE_MODE = "preferred_operator_surface"
ACTIVE_PATH_REF = "me_anna_sdk_gateway.call_backvoice_lane"
FALLBACK_PATH_REF = "consult_backvoice_via_worker"
AUDIT_MODE = "sync_first_10_turns"
DEFAULT_TIMEOUT_SECONDS = 10
DEFAULT_CONSULT_CLASS_ALLOWLIST = ["self_identity"]
DEFAULT_AUDIT_SAMPLE_GOAL = 10
ROUTINE_WIDENING_FAMILIES = [
    "self_identity",
    "uncertainty_assessment",
    "meaning_reflection",
    "operator_relationship",
]
SEPARATE_MAIN_REVIEW_FAMILIES = [
    "world_runtime",
    "mutation_planning",
    "consequence_boundary",
]
GATE_STATE_DISABLED = "disabled"
GATE_STATE_COLLECTING = "cutover_collecting"
GATE_STATE_READY = "cutover_ready_to_widen"
GATE_STATE_AUTO_DISABLED = "auto_disabled"
FAMILY_GATE_STATE_COLLECTING = "collecting"
FAMILY_GATE_STATE_QUALIFIED = "qualified"
FAMILY_GATE_STATE_AUTO_DISABLED = "auto_disabled"
PRIMARY_SYNTHETIC_MARKER = "sdk_backvoice_cutover_primary"
FALLBACK_SYNTHETIC_MARKER = "sdk_backvoice_cutover_fallback"
AUDIT_SYNTHETIC_MARKER = "sdk_backvoice_cutover_audit"

LEGACY_TO_CANONICAL_CONSULT_CLASS = {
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


def coerce_text(value: Any) -> str:
    return me_anna_sdk_registry.coerce_text(value)


def coerce_bool(value: Any) -> bool:
    return me_anna_sdk_registry.coerce_bool(value)


def coerce_int(value: Any, default: int = 0) -> int:
    return me_anna_sdk_registry.coerce_int(value, default)


def canonicalize_consult_class(value: Any) -> str:
    return LEGACY_TO_CANONICAL_CONSULT_CLASS.get(coerce_text(value).lower(), coerce_text(value).lower())


def normalize_consult_class_allowlist(value: Any) -> list[str]:
    normalized = [
        canonicalize_consult_class(item)
        for item in me_anna_sdk_registry.coerce_string_list(value, max_items=12)
        if canonicalize_consult_class(item)
    ]
    if not normalized:
        return list(DEFAULT_CONSULT_CLASS_ALLOWLIST)
    deduped: list[str] = []
    for item in normalized:
        if item not in deduped:
            deduped.append(item)
    return deduped


def dedupe_consult_classes(values: list[str]) -> list[str]:
    deduped: list[str] = []
    for item in values:
        normalized = canonicalize_consult_class(item)
        if normalized and normalized not in deduped:
            deduped.append(normalized)
    return deduped


def separate_main_review_families_in(values: Any) -> list[str]:
    blocked: list[str] = []
    for item in normalize_consult_class_allowlist(values):
        if item in SEPARATE_MAIN_REVIEW_FAMILIES and item not in blocked:
            blocked.append(item)
    return blocked


def routine_widening_family_allowed(value: Any) -> bool:
    return canonicalize_consult_class(value) in ROUTINE_WIDENING_FAMILIES


def normalize_family_gate_state(
    value: Any,
    *,
    auto_disabled: bool = False,
    audit_goal_reached: bool = False,
) -> str:
    normalized = coerce_text(value).lower()
    if normalized in {
        FAMILY_GATE_STATE_COLLECTING,
        FAMILY_GATE_STATE_QUALIFIED,
        FAMILY_GATE_STATE_AUTO_DISABLED,
    }:
        return normalized
    if auto_disabled:
        return FAMILY_GATE_STATE_AUTO_DISABLED
    if audit_goal_reached:
        return FAMILY_GATE_STATE_QUALIFIED
    return FAMILY_GATE_STATE_COLLECTING


def default_family_state(consult_class: str, *, audit_sample_goal: int = DEFAULT_AUDIT_SAMPLE_GOAL) -> dict[str, Any]:
    return {
        "consultClass": canonicalize_consult_class(consult_class),
        "gateState": FAMILY_GATE_STATE_COLLECTING,
        "auditSampleGoal": max(1, int(audit_sample_goal or DEFAULT_AUDIT_SAMPLE_GOAL)),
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


def normalize_family_state(
    consult_class: str,
    value: Any,
    *,
    default_audit_sample_goal: int = DEFAULT_AUDIT_SAMPLE_GOAL,
) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    audit_sample_goal = max(1, coerce_int(payload.get("auditSampleGoal"), default_audit_sample_goal))
    clean_cutover_turn_count = max(0, coerce_int(payload.get("cleanCutoverTurnCount")))
    auto_disabled = coerce_bool(payload.get("autoDisabled"))
    gate_state = normalize_family_gate_state(
        payload.get("gateState"),
        auto_disabled=auto_disabled,
        audit_goal_reached=clean_cutover_turn_count >= audit_sample_goal,
    )
    state = default_family_state(consult_class, audit_sample_goal=audit_sample_goal)
    state.update(
        {
            "gateState": gate_state,
            "auditSampleGoal": audit_sample_goal,
            "cutoverTurnCount": max(0, coerce_int(payload.get("cutoverTurnCount"))),
            "cleanCutoverTurnCount": clean_cutover_turn_count,
            "fallbackCount": max(0, coerce_int(payload.get("fallbackCount"))),
            "auditMismatchCount": max(0, coerce_int(payload.get("auditMismatchCount"))),
            "auditVisibleLeakCount": max(0, coerce_int(payload.get("auditVisibleLeakCount"))),
            "auditArtifactLeakCount": max(0, coerce_int(payload.get("auditArtifactLeakCount"))),
            "auditResidueCount": max(0, coerce_int(payload.get("auditResidueCount"))),
            "consecutivePrimaryFailureCount": max(0, coerce_int(payload.get("consecutivePrimaryFailureCount"))),
            "latestAttempt": payload.get("latestAttempt") if isinstance(payload.get("latestAttempt"), dict) else {},
            "latestPassingAttempt": payload.get("latestPassingAttempt") if isinstance(payload.get("latestPassingAttempt"), dict) else {},
            "autoDisabled": auto_disabled,
            "autoDisabledAt": coerce_text(payload.get("autoDisabledAt")),
            "autoDisableReason": coerce_text(payload.get("autoDisableReason")),
            "updatedAt": coerce_text(payload.get("updatedAt")),
            "summary": coerce_text(payload.get("summary")),
        }
    )
    return state


def migrate_family_states(payload: dict[str, Any], *, audit_sample_goal: int) -> dict[str, Any]:
    raw_family_states = payload.get("familyStates") if isinstance(payload.get("familyStates"), dict) else {}
    family_states: dict[str, Any] = {}
    for key, item in raw_family_states.items():
        normalized_key = canonicalize_consult_class(key)
        if not normalized_key:
            continue
        family_states[normalized_key] = normalize_family_state(
            normalized_key,
            item,
            default_audit_sample_goal=audit_sample_goal,
        )

    if not family_states:
        legacy_class = canonicalize_consult_class(
            ((payload.get("latestPassingAttempt") or {}) if isinstance(payload.get("latestPassingAttempt"), dict) else {}).get("consultClass")
            or ((payload.get("latestAttempt") or {}) if isinstance(payload.get("latestAttempt"), dict) else {}).get("consultClass")
            or "self_identity"
        )
        family_states[legacy_class] = normalize_family_state(
            legacy_class,
            {
                "gateState": payload.get("gateState"),
                "auditSampleGoal": audit_sample_goal,
                "cutoverTurnCount": payload.get("cutoverTurnCount"),
                "cleanCutoverTurnCount": payload.get("cleanCutoverTurnCount"),
                "fallbackCount": payload.get("fallbackCount"),
                "auditMismatchCount": payload.get("auditMismatchCount"),
                "auditVisibleLeakCount": payload.get("auditVisibleLeakCount"),
                "auditArtifactLeakCount": payload.get("auditArtifactLeakCount"),
                "auditResidueCount": payload.get("auditResidueCount"),
                "consecutivePrimaryFailureCount": payload.get("consecutivePrimaryFailureCount"),
                "latestAttempt": payload.get("latestAttempt"),
                "latestPassingAttempt": payload.get("latestPassingAttempt"),
                "autoDisabled": payload.get("autoDisabled"),
                "autoDisabledAt": payload.get("autoDisabledAt"),
                "autoDisableReason": payload.get("autoDisableReason"),
                "updatedAt": payload.get("updatedAt"),
                "summary": payload.get("summary"),
            },
            default_audit_sample_goal=audit_sample_goal,
        )

    return family_states


def normalize_cutover_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    enabled = coerce_bool(payload.get("enabled"))
    clean_cutover_turn_count = max(0, coerce_int(payload.get("cleanCutoverTurnCount")))
    audit_sample_goal = max(1, coerce_int(payload.get("auditSampleGoal"), DEFAULT_AUDIT_SAMPLE_GOAL))
    auto_disabled = coerce_bool(payload.get("autoDisabled"))
    family_states = migrate_family_states(payload, audit_sample_goal=audit_sample_goal)

    qualified_families = dedupe_consult_classes(
        me_anna_sdk_registry.coerce_string_list(payload.get("qualifiedFamilies"), max_items=12)
        + [key for key, item in family_states.items() if coerce_text((item or {}).get("gateState")) == FAMILY_GATE_STATE_QUALIFIED]
    )
    active_widening_family = canonicalize_consult_class(payload.get("activeWideningFamily"))
    if active_widening_family and active_widening_family not in family_states:
        family_states[active_widening_family] = normalize_family_state(
            active_widening_family,
            {},
            default_audit_sample_goal=audit_sample_goal,
        )
    if active_widening_family in qualified_families:
        active_widening_family = ""

    consult_class_allowlist = normalize_consult_class_allowlist(payload.get("consultClassAllowlist"))
    consult_class_allowlist = dedupe_consult_classes(consult_class_allowlist + qualified_families)
    if active_widening_family:
        consult_class_allowlist = dedupe_consult_classes(consult_class_allowlist + [active_widening_family])

    gate_state = me_anna_sdk_registry.normalize_cutover_gate_state(
        payload.get("gateState"),
        enabled=enabled,
        auto_disabled=auto_disabled,
        audit_goal_reached=(enabled and not active_widening_family and bool(qualified_families))
        or clean_cutover_turn_count >= audit_sample_goal,
    )
    if auto_disabled:
        gate_state = GATE_STATE_AUTO_DISABLED
    elif enabled and active_widening_family:
        gate_state = GATE_STATE_COLLECTING
    elif enabled and qualified_families:
        gate_state = GATE_STATE_READY
    elif enabled:
        gate_state = GATE_STATE_COLLECTING
    else:
        gate_state = GATE_STATE_DISABLED

    return {
        "enabled": enabled,
        "scope": coerce_text(payload.get("scope")) or CUTOVER_SCOPE,
        "sessionScopeMode": coerce_text(payload.get("sessionScopeMode")) or SESSION_SCOPE_MODE,
        "consultClassAllowlist": consult_class_allowlist,
        "qualifiedFamilies": qualified_families,
        "activeWideningFamily": active_widening_family,
        "familyStates": family_states,
        "activePathRef": coerce_text(payload.get("activePathRef")) or ACTIVE_PATH_REF,
        "fallbackPathRef": coerce_text(payload.get("fallbackPathRef")) or FALLBACK_PATH_REF,
        "auditMode": coerce_text(payload.get("auditMode")) or AUDIT_MODE,
        "timeoutSeconds": max(5, coerce_int(payload.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS)),
        "auditSampleGoal": audit_sample_goal,
        "cutoverTurnCount": max(0, coerce_int(payload.get("cutoverTurnCount"))),
        "cleanCutoverTurnCount": clean_cutover_turn_count,
        "fallbackCount": max(0, coerce_int(payload.get("fallbackCount"))),
        "auditMismatchCount": max(0, coerce_int(payload.get("auditMismatchCount"))),
        "auditVisibleLeakCount": max(0, coerce_int(payload.get("auditVisibleLeakCount"))),
        "auditArtifactLeakCount": max(0, coerce_int(payload.get("auditArtifactLeakCount"))),
        "auditResidueCount": max(0, coerce_int(payload.get("auditResidueCount"))),
        "consecutivePrimaryFailureCount": max(0, coerce_int(payload.get("consecutivePrimaryFailureCount"))),
        "autoDisabled": auto_disabled,
        "autoDisabledAt": coerce_text(payload.get("autoDisabledAt")),
        "autoDisableReason": coerce_text(payload.get("autoDisableReason")),
        "gateState": gate_state,
        "latestAttempt": payload.get("latestAttempt") if isinstance(payload.get("latestAttempt"), dict) else {},
        "latestPassingAttempt": payload.get("latestPassingAttempt") if isinstance(payload.get("latestPassingAttempt"), dict) else {},
        "lastCutoverAt": coerce_text(payload.get("lastCutoverAt")),
        "updatedAt": coerce_text(payload.get("updatedAt")),
        "summary": coerce_text(payload.get("summary")),
    }


def load_cutover_state(workspace) -> dict[str, Any]:
    sdk_state = me_anna_sdk_registry.load_sdk_runtime_state(workspace)
    return normalize_cutover_state(sdk_state.get("backvoiceConsultCutoverState"))


def primary_cutover_enabled_for_turn(
    workspace,
    *,
    turn_mode: str,
    session_key: str,
    scope_session_key: str,
    consult_class: str,
    consult_target: str,
) -> tuple[bool, dict[str, Any], str]:
    cutover_state = load_cutover_state(workspace)
    normalized_consult_class = canonicalize_consult_class(consult_class)
    if not bool(cutover_state.get("enabled")):
        return False, cutover_state, "disabled"
    if coerce_text(cutover_state.get("gateState")) == GATE_STATE_AUTO_DISABLED or bool(cutover_state.get("autoDisabled")):
        return False, cutover_state, "auto_disabled"
    if coerce_text(turn_mode) != "interactive_execute":
        return False, cutover_state, "turn_mode_not_interactive_execute"
    if me_anna_sdk_registry.is_synthetic_session_key(session_key):
        return False, cutover_state, "synthetic_session"
    if coerce_text(cutover_state.get("sessionScopeMode")) == SESSION_SCOPE_MODE and coerce_text(session_key) != coerce_text(scope_session_key):
        return False, cutover_state, "session_scope_mismatch"
    if coerce_text(consult_target) not in {"backvoice", "both"}:
        return False, cutover_state, "consult_target_not_backvoice"
    if normalized_consult_class not in normalize_consult_class_allowlist(cutover_state.get("consultClassAllowlist")):
        return False, cutover_state, "consult_class_not_allowed"

    family_states = cutover_state.get("familyStates") if isinstance(cutover_state.get("familyStates"), dict) else {}
    family_state = family_states.get(normalized_consult_class) if isinstance(family_states.get(normalized_consult_class), dict) else {}
    if normalized_consult_class in normalize_consult_class_allowlist(cutover_state.get("qualifiedFamilies")):
        return True, cutover_state, ""
    if normalized_consult_class == canonicalize_consult_class(cutover_state.get("activeWideningFamily")):
        if coerce_text(family_state.get("gateState")) == FAMILY_GATE_STATE_AUTO_DISABLED:
            return False, cutover_state, "family_auto_disabled"
        return True, cutover_state, ""
    return False, cutover_state, "consult_class_not_active"


def should_run_sync_audit(cutover_state: dict[str, Any], *, consult_class: str) -> bool:
    if not isinstance(cutover_state, dict):
        return False
    if not bool(cutover_state.get("enabled")):
        return False
    if coerce_text(cutover_state.get("auditMode")) != AUDIT_MODE:
        return False
    normalized_consult_class = canonicalize_consult_class(consult_class)
    if normalized_consult_class != canonicalize_consult_class(cutover_state.get("activeWideningFamily")):
        return False
    family_states = cutover_state.get("familyStates") if isinstance(cutover_state.get("familyStates"), dict) else {}
    family_state = family_states.get(normalized_consult_class) if isinstance(family_states.get(normalized_consult_class), dict) else {}
    if coerce_text(family_state.get("gateState")) != FAMILY_GATE_STATE_COLLECTING:
        return False
    return max(0, coerce_int(family_state.get("cleanCutoverTurnCount"))) < max(
        1,
        coerce_int(family_state.get("auditSampleGoal"), DEFAULT_AUDIT_SAMPLE_GOAL),
    )


def set_cutover_configuration(
    workspace,
    *,
    enabled: bool,
    timeout_seconds: int,
    session_scope_mode: str = SESSION_SCOPE_MODE,
    consult_classes: list[str] | None = None,
    widening_family: str = "",
    audit_sample_goal: int = DEFAULT_AUDIT_SAMPLE_GOAL,
    notes: str = "",
) -> dict[str, Any]:
    current = review_cutover_configuration(workspace)
    consult_class_allowlist = normalize_consult_class_allowlist(consult_classes or current.get("consultClassAllowlist"))
    resolved_audit_sample_goal = max(1, int(audit_sample_goal or current.get("auditSampleGoal") or DEFAULT_AUDIT_SAMPLE_GOAL))
    resolved_enabled = bool(enabled)
    requested_widening_family = canonicalize_consult_class(widening_family)
    qualified_families = dedupe_consult_classes(list(current.get("qualifiedFamilies") or []))
    family_states = {
        key: normalize_family_state(
            key,
            item,
            default_audit_sample_goal=resolved_audit_sample_goal,
        )
        for key, item in ((current.get("familyStates") or {}) if isinstance(current.get("familyStates"), dict) else {}).items()
        if canonicalize_consult_class(key)
    }
    for consult_class in consult_class_allowlist:
        family_states.setdefault(
            consult_class,
            normalize_family_state(consult_class, {}, default_audit_sample_goal=resolved_audit_sample_goal),
        )
    if "self_identity" in family_states and coerce_text((family_states["self_identity"] or {}).get("gateState")) != FAMILY_GATE_STATE_AUTO_DISABLED:
        if (
            max(0, coerce_int((family_states["self_identity"] or {}).get("cleanCutoverTurnCount"))) >= max(
                1,
                coerce_int((family_states["self_identity"] or {}).get("auditSampleGoal"), resolved_audit_sample_goal),
            )
            or "self_identity" in qualified_families
        ):
            family_states["self_identity"]["gateState"] = FAMILY_GATE_STATE_QUALIFIED
            if "self_identity" not in qualified_families:
                qualified_families.append("self_identity")
    active_widening_family = ""
    if resolved_enabled and requested_widening_family and requested_widening_family in consult_class_allowlist and requested_widening_family not in qualified_families:
        active_widening_family = requested_widening_family
        family_states[requested_widening_family] = normalize_family_state(
            requested_widening_family,
            family_states.get(requested_widening_family),
            default_audit_sample_goal=resolved_audit_sample_goal,
        )
        family_states[requested_widening_family]["gateState"] = FAMILY_GATE_STATE_COLLECTING
        family_states[requested_widening_family]["auditSampleGoal"] = resolved_audit_sample_goal
    gate_state = GATE_STATE_DISABLED
    if resolved_enabled and active_widening_family:
        gate_state = GATE_STATE_COLLECTING
    elif resolved_enabled and qualified_families:
        gate_state = GATE_STATE_READY
    elif resolved_enabled:
        gate_state = GATE_STATE_COLLECTING
    summary = coerce_text(notes) or (
        f"SDK backvoice cutover {'enabled' if resolved_enabled else 'disabled'} with {max(5, int(timeout_seconds or DEFAULT_TIMEOUT_SECONDS))}s timeout."
    )
    return me_anna_sdk_registry.record_backvoice_consult_cutover_configuration(
        workspace,
        enabled=resolved_enabled,
        timeout_seconds=max(5, int(timeout_seconds or DEFAULT_TIMEOUT_SECONDS)),
        session_scope_mode=coerce_text(session_scope_mode) or SESSION_SCOPE_MODE,
        consult_class_allowlist=consult_class_allowlist,
        widening_family=active_widening_family,
        qualified_families=qualified_families,
        family_states=family_states,
        audit_sample_goal=resolved_audit_sample_goal,
        consecutive_primary_failure_count=0 if resolved_enabled else max(0, coerce_int(current.get("consecutivePrimaryFailureCount"))),
        auto_disabled=False,
        auto_disabled_at="",
        auto_disable_reason="",
        gate_state=gate_state,
        summary=summary,
        scope=CUTOVER_SCOPE,
        active_path_ref=ACTIVE_PATH_REF,
        fallback_path_ref=FALLBACK_PATH_REF,
        audit_mode=AUDIT_MODE,
    )


def review_cutover_configuration(workspace) -> dict[str, Any]:
    return normalize_cutover_state(load_cutover_state(workspace))


def run_primary_sdk_backvoice(
    workspace,
    *,
    advisory_prompt: str,
    request_id: str,
    trace_id: str,
) -> tuple[bool, dict[str, Any]]:
    config = me_anna_sdk_gateway.load_gateway_config(workspace)
    return me_anna_sdk_gateway.call_backvoice_lane(
        workspace,
        config,
        advisory_prompt,
        request_id,
        trace_id,
        synthetic_marker=PRIMARY_SYNTHETIC_MARKER,
    )


def build_cutover_attempt(
    *,
    turn_id: str,
    session_key: str,
    scope_session_key: str,
    consult_class: str,
    consult_target: str,
    primary_status: str,
    primary_failure_reason: str,
    primary_winner_used: bool,
    fallback_used: bool,
    fallback_status: str,
    fallback_failure_reason: str,
    audit_ran: bool,
    audit_status: str,
    audit_latency_ms: int,
    visible_leak: bool,
    artifact_leak: bool,
    session_residue_observed: bool,
    response_shape_match: bool,
    provider_envelope_version: str,
    summary: str,
    gate_state_at_record: str,
) -> dict[str, Any]:
    return {
        "turnId": coerce_text(turn_id),
        "sessionKey": coerce_text(session_key),
        "scopeSessionKey": coerce_text(scope_session_key),
        "consultClass": canonicalize_consult_class(consult_class),
        "consultTarget": coerce_text(consult_target),
        "primaryStatus": coerce_text(primary_status) or "FAIL",
        "primaryFailureReason": coerce_text(primary_failure_reason),
        "primaryWinnerUsed": bool(primary_winner_used),
        "fallbackUsed": bool(fallback_used),
        "fallbackStatus": coerce_text(fallback_status),
        "fallbackFailureReason": coerce_text(fallback_failure_reason),
        "auditRan": bool(audit_ran),
        "auditStatus": coerce_text(audit_status),
        "auditLatencyMs": max(0, int(audit_latency_ms or 0)),
        "visibleLeak": bool(visible_leak),
        "artifactLeak": bool(artifact_leak),
        "sessionResidueObserved": bool(session_residue_observed),
        "responseShapeMatch": bool(response_shape_match),
        "providerEnvelopeVersion": coerce_text(provider_envelope_version),
        "summary": coerce_text(summary),
        "gateStateAtRecord": coerce_text(gate_state_at_record) or GATE_STATE_COLLECTING,
    }
