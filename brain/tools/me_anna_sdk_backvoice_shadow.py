from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid
from typing import Any

import me_anna_sdk_compare_contract as sdk_compare
import me_anna_sdk_gateway
import me_anna_sdk_registry


SHADOW_SCOPE = "ordinary_turn"
SHADOW_MODE = "inline_bounded"
ACTIVE_PATH_REF = "consult_backvoice_via_worker"
SHADOW_PATH_REF = "me_anna_sdk_gateway.call_backvoice_lane"
DEFAULT_TIMEOUT_SECONDS = 10
DEFAULT_SESSION_SCOPE_MODE = "preferred_operator_surface"
DEFAULT_CONSULT_CLASS_ALLOWLIST = ["self_identity"]
DEFAULT_SAMPLE_GOAL = 10
DEFAULT_SAMPLE_COOLDOWN_MINUTES = 1
COMPARISON_CLASS_DEFAULT = "live_shadow"
COMPARISON_CLASS_LOCAL_PROOF = "local_proof"
COMPARISON_CLASS_LIVE_SHADOW = "live_shadow"
GATE_STATE_DISABLED = "disabled"
GATE_STATE_COLLECTING = "collecting"
GATE_STATE_READY = "ready_for_sdk_2c"
GATE_STATE_AUTO_DISABLED = "auto_disabled"
SHADOW_SYNTHETIC_MARKER = "sdk_backvoice_consult_shadow"


def coerce_text(value: Any) -> str:
    return me_anna_sdk_registry.coerce_text(value)


def coerce_bool(value: Any) -> bool:
    return me_anna_sdk_registry.coerce_bool(value)


def coerce_int(value: Any, default: int = 0) -> int:
    return me_anna_sdk_registry.coerce_int(value, default)


def normalize_consult_class_allowlist(value: Any) -> list[str]:
    normalized = [
        me_anna_sdk_registry.coerce_text(item).lower()
        for item in me_anna_sdk_registry.coerce_string_list(value, max_items=12)
        if me_anna_sdk_registry.coerce_text(item)
    ]
    if not normalized:
        return list(DEFAULT_CONSULT_CLASS_ALLOWLIST)
    deduped: list[str] = []
    for item in normalized:
        if item not in deduped:
            deduped.append(item)
    return deduped


def normalize_comparison_class(value: Any, session_key: Any = "") -> str:
    return me_anna_sdk_registry.normalize_shadow_comparison_class(value, session_key)


def normalize_gate_state(
    value: Any,
    *,
    enabled: bool = False,
    auto_disabled: bool = False,
    sample_goal_reached: bool = False,
) -> str:
    return me_anna_sdk_registry.normalize_shadow_gate_state(
        value,
        enabled=enabled,
        auto_disabled=auto_disabled,
        sample_goal_reached=sample_goal_reached,
    )


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        return None


def compute_next_live_eligible_at(shadow_state: dict[str, Any]) -> str:
    last_live = parse_iso(shadow_state.get("lastLiveComparisonAt"))
    if last_live is None:
        return ""
    cooldown_minutes = max(0, coerce_int(shadow_state.get("sampleCooldownMinutes"), DEFAULT_SAMPLE_COOLDOWN_MINUTES))
    if cooldown_minutes <= 0:
        return ""
    return (last_live + timedelta(minutes=cooldown_minutes)).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def cooldown_active(shadow_state: dict[str, Any], *, now_value: str = "") -> bool:
    next_eligible = parse_iso(compute_next_live_eligible_at(shadow_state))
    if next_eligible is None:
        return False
    current = parse_iso(now_value) if now_value else datetime.now(timezone.utc)
    return current < next_eligible


def normalize_shadow_comparison(
    value: Any,
    *,
    sample_cooldown_minutes: int = DEFAULT_SAMPLE_COOLDOWN_MINUTES,
    gate_state: str = "",
) -> dict[str, Any]:
    return me_anna_sdk_registry.normalize_shadow_comparison_payload(
        value,
        sample_cooldown_minutes=sample_cooldown_minutes,
        gate_state=gate_state,
    )


def normalize_shadow_state(value: Any) -> dict[str, Any]:
    payload = value if isinstance(value, dict) else {}
    enabled = coerce_bool(payload.get("enabled"))
    live_clean_count = max(0, coerce_int(payload.get("liveCleanComparisonCount")))
    sample_goal = max(1, coerce_int(payload.get("sampleGoal"), DEFAULT_SAMPLE_GOAL))
    auto_disabled = coerce_bool(payload.get("autoDisabled"))
    gate_state = normalize_gate_state(
        payload.get("gateState"),
        enabled=enabled,
        auto_disabled=auto_disabled,
        sample_goal_reached=live_clean_count >= sample_goal,
    )
    return {
        "enabled": enabled,
        "scope": coerce_text(payload.get("scope")) or SHADOW_SCOPE,
        "mode": coerce_text(payload.get("mode")) or SHADOW_MODE,
        "activePathRef": coerce_text(payload.get("activePathRef")) or ACTIVE_PATH_REF,
        "shadowPathRef": coerce_text(payload.get("shadowPathRef")) or SHADOW_PATH_REF,
        "sessionScopeMode": coerce_text(payload.get("sessionScopeMode")) or DEFAULT_SESSION_SCOPE_MODE,
        "consultClassAllowlist": normalize_consult_class_allowlist(payload.get("consultClassAllowlist")),
        "sampleGoal": sample_goal,
        "sampleCooldownMinutes": max(0, coerce_int(payload.get("sampleCooldownMinutes"), DEFAULT_SAMPLE_COOLDOWN_MINUTES)),
        "comparisonClassDefault": normalize_comparison_class(payload.get("comparisonClassDefault")),
        "timeoutSeconds": max(5, coerce_int(payload.get("timeoutSeconds"), DEFAULT_TIMEOUT_SECONDS)),
        "latestComparison": normalize_shadow_comparison(
            payload.get("latestComparison"),
            sample_cooldown_minutes=max(0, coerce_int(payload.get("sampleCooldownMinutes"), DEFAULT_SAMPLE_COOLDOWN_MINUTES)),
            gate_state=gate_state,
        ),
        "latestPassingComparison": normalize_shadow_comparison(
            payload.get("latestPassingComparison"),
            sample_cooldown_minutes=max(0, coerce_int(payload.get("sampleCooldownMinutes"), DEFAULT_SAMPLE_COOLDOWN_MINUTES)),
            gate_state=gate_state,
        ),
        "comparisonCount": max(0, coerce_int(payload.get("comparisonCount"))),
        "mismatchCount": max(0, coerce_int(payload.get("mismatchCount"))),
        "visibleLeakCount": max(0, coerce_int(payload.get("visibleLeakCount"))),
        "artifactLeakCount": max(0, coerce_int(payload.get("artifactLeakCount"))),
        "residueCount": max(0, coerce_int(payload.get("residueCount"))),
        "liveComparisonCount": max(0, coerce_int(payload.get("liveComparisonCount"))),
        "liveCleanComparisonCount": live_clean_count,
        "localProofComparisonCount": max(0, coerce_int(payload.get("localProofComparisonCount"))),
        "consecutiveLiveFailureCount": max(0, coerce_int(payload.get("consecutiveLiveFailureCount"))),
        "autoDisabled": auto_disabled,
        "autoDisabledAt": coerce_text(payload.get("autoDisabledAt")),
        "autoDisableReason": coerce_text(payload.get("autoDisableReason")),
        "gateState": gate_state,
        "lastLiveComparisonAt": coerce_text(payload.get("lastLiveComparisonAt")),
        "nextEligibleAt": compute_next_live_eligible_at(payload if isinstance(payload, dict) else {}),
        "updatedAt": coerce_text(payload.get("updatedAt")),
        "summary": coerce_text(payload.get("summary")),
    }


def load_shadow_state(workspace) -> dict[str, Any]:
    sdk_state = me_anna_sdk_registry.load_sdk_runtime_state(workspace)
    return normalize_shadow_state(sdk_state.get("backvoiceConsultShadowState"))


def shadow_enabled_for_turn(
    workspace,
    *,
    turn_mode: str,
    session_key: str,
    consult_class: str,
    consult_target: str,
    active_consult: dict[str, Any] | None,
) -> tuple[bool, dict[str, Any], str]:
    shadow_state = load_shadow_state(workspace)
    if not bool(shadow_state.get("enabled")):
        return False, shadow_state, "disabled"
    if coerce_text(turn_mode) != "interactive_execute":
        return False, shadow_state, "turn_mode_not_interactive_execute"
    if me_anna_sdk_registry.is_synthetic_session_key(session_key):
        return False, shadow_state, "synthetic_session"
    if coerce_text(consult_class) == "none":
        return False, shadow_state, "ordinary_turn_consult_not_active"
    if coerce_text(consult_target) not in {"backvoice", "both"}:
        return False, shadow_state, "consult_target_not_backvoice"
    consult_payload = active_consult if isinstance(active_consult, dict) else {}
    selected_result = consult_payload.get("selectedResult") if isinstance(consult_payload.get("selectedResult"), dict) else {}
    if not consult_payload or not selected_result:
        return False, shadow_state, "active_consult_unavailable"
    if coerce_text(consult_payload.get("status")).lower() != "pass":
        return False, shadow_state, "active_consult_not_pass"
    return True, shadow_state, ""


def live_shadow_sampling_gate(
    workspace,
    *,
    turn_mode: str,
    session_key: str,
    consult_class: str,
    consult_target: str,
    active_consult: dict[str, Any] | None,
    scope_session_key: str,
    comparison_class: str = COMPARISON_CLASS_LIVE_SHADOW,
    now_value: str = "",
) -> tuple[bool, dict[str, Any], str]:
    eligible, shadow_state, reason = shadow_enabled_for_turn(
        workspace,
        turn_mode=turn_mode,
        session_key=session_key,
        consult_class=consult_class,
        consult_target=consult_target,
        active_consult=active_consult,
    )
    if not eligible:
        return False, shadow_state, reason
    if normalize_comparison_class(comparison_class, session_key) != COMPARISON_CLASS_LIVE_SHADOW:
        return True, shadow_state, ""
    if coerce_text(shadow_state.get("sessionScopeMode")) == DEFAULT_SESSION_SCOPE_MODE and coerce_text(session_key) != coerce_text(scope_session_key):
        return False, shadow_state, "session_scope_mismatch"
    if coerce_text(consult_class).lower() not in normalize_consult_class_allowlist(shadow_state.get("consultClassAllowlist")):
        return False, shadow_state, "consult_class_not_allowed"
    if normalize_gate_state(
        shadow_state.get("gateState"),
        enabled=bool(shadow_state.get("enabled")),
        auto_disabled=bool(shadow_state.get("autoDisabled")),
        sample_goal_reached=max(0, coerce_int(shadow_state.get("liveCleanComparisonCount"))) >= max(1, coerce_int(shadow_state.get("sampleGoal"), DEFAULT_SAMPLE_GOAL)),
    ) != GATE_STATE_COLLECTING:
        return False, shadow_state, "gate_not_collecting"
    if cooldown_active(shadow_state, now_value=now_value):
        return False, shadow_state, "cooldown_active"
    if max(0, coerce_int(shadow_state.get("liveCleanComparisonCount"))) >= max(1, coerce_int(shadow_state.get("sampleGoal"), DEFAULT_SAMPLE_GOAL)):
        return False, shadow_state, "sample_goal_reached"
    return True, shadow_state, ""


def set_shadow_configuration(
    workspace,
    *,
    enabled: bool,
    timeout_seconds: int,
    session_scope_mode: str = DEFAULT_SESSION_SCOPE_MODE,
    consult_classes: list[str] | None = None,
    sample_goal: int = DEFAULT_SAMPLE_GOAL,
    sample_cooldown_minutes: int = DEFAULT_SAMPLE_COOLDOWN_MINUTES,
    notes: str = "",
) -> dict[str, Any]:
    current = review_shadow_configuration(workspace)
    consult_class_allowlist = normalize_consult_class_allowlist(consult_classes or current.get("consultClassAllowlist"))
    resolved_sample_goal = max(1, int(sample_goal or current.get("sampleGoal") or DEFAULT_SAMPLE_GOAL))
    resolved_enabled = bool(enabled)
    live_clean_count = max(0, coerce_int(current.get("liveCleanComparisonCount")))
    auto_disabled = False
    auto_disabled_at = ""
    auto_disable_reason = ""
    gate_state = GATE_STATE_COLLECTING if resolved_enabled else GATE_STATE_DISABLED
    if live_clean_count >= resolved_sample_goal:
        resolved_enabled = False
        gate_state = GATE_STATE_READY
    elif not resolved_enabled and normalize_gate_state(
        current.get("gateState"),
        enabled=bool(current.get("enabled")),
        auto_disabled=bool(current.get("autoDisabled")),
        sample_goal_reached=live_clean_count >= resolved_sample_goal,
    ) == GATE_STATE_AUTO_DISABLED:
        auto_disabled = True
        auto_disabled_at = coerce_text(current.get("autoDisabledAt"))
        auto_disable_reason = coerce_text(current.get("autoDisableReason"))
        gate_state = GATE_STATE_AUTO_DISABLED
    summary = coerce_text(notes) or (
        f"SDK backvoice ordinary-turn shadow {'enabled' if resolved_enabled else 'disabled'} with {max(5, int(timeout_seconds or DEFAULT_TIMEOUT_SECONDS))}s timeout."
    )
    return me_anna_sdk_registry.record_backvoice_consult_shadow_configuration(
        workspace,
        enabled=resolved_enabled,
        timeout_seconds=max(5, int(timeout_seconds or DEFAULT_TIMEOUT_SECONDS)),
        session_scope_mode=coerce_text(session_scope_mode) or DEFAULT_SESSION_SCOPE_MODE,
        consult_class_allowlist=consult_class_allowlist,
        sample_goal=resolved_sample_goal,
        sample_cooldown_minutes=max(
            0,
            int(sample_cooldown_minutes if sample_cooldown_minutes is not None else DEFAULT_SAMPLE_COOLDOWN_MINUTES),
        ),
        comparison_class_default=COMPARISON_CLASS_DEFAULT,
        consecutive_live_failure_count=0 if resolved_enabled else max(0, coerce_int(current.get("consecutiveLiveFailureCount"))),
        auto_disabled=auto_disabled,
        auto_disabled_at=auto_disabled_at,
        auto_disable_reason=auto_disable_reason,
        gate_state=gate_state,
        summary=summary,
        scope=SHADOW_SCOPE,
        mode=SHADOW_MODE,
        active_path_ref=ACTIVE_PATH_REF,
        shadow_path_ref=SHADOW_PATH_REF,
    )


def review_shadow_configuration(workspace) -> dict[str, Any]:
    return normalize_shadow_state(load_shadow_state(workspace))


def run_ordinary_turn_shadow_compare(
    workspace,
    *,
    prompt: str,
    advisory_prompt: str,
    turn_mode: str,
    session_key: str,
    turn_id: str,
    consult_class: str,
    consult_target: str,
    active_consult: dict[str, Any],
    comparison_class: str = COMPARISON_CLASS_DEFAULT,
    scope_session_key: str = "",
    sample_goal_eligible: bool = True,
    sample_cooldown_minutes: int = DEFAULT_SAMPLE_COOLDOWN_MINUTES,
    gate_state_at_record: str = GATE_STATE_COLLECTING,
) -> dict[str, Any] | None:
    eligible, shadow_state, _reason = shadow_enabled_for_turn(
        workspace,
        turn_mode=turn_mode,
        session_key=session_key,
        consult_class=consult_class,
        consult_target=consult_target,
        active_consult=active_consult,
    )
    if not eligible:
        return None
    before_latest_turn_id = coerce_text((sdk_compare.latest_visible_turn_row(workspace) or {}).get("turn_id"))
    config = me_anna_sdk_gateway.load_gateway_config(workspace)
    request_id = f"sdkshadow_{turn_id[:12]}"
    trace_id = uuid.uuid4().hex
    ok, shadow_result = me_anna_sdk_gateway.call_backvoice_lane(
        workspace,
        config,
        advisory_prompt or prompt,
        request_id,
        trace_id,
        synthetic_marker=SHADOW_SYNTHETIC_MARKER,
    )
    comparison = sdk_compare.normalize_backvoice_shadow_compare(
        workspace=workspace,
        turn_id=turn_id,
        session_key=session_key,
        consult_class=consult_class,
        consult_target=consult_target,
        active_consult=active_consult,
        shadow_result=shadow_result,
        before_latest_turn_id=before_latest_turn_id,
        comparison_class=normalize_comparison_class(comparison_class, session_key),
        scope_session_key=scope_session_key,
        sample_goal_eligible=sample_goal_eligible,
        sample_cooldown_minutes=sample_cooldown_minutes,
        gate_state_at_record=gate_state_at_record,
    )
    mismatch = bool(
        coerce_text(comparison.get("shadowStatus")).upper() != "PASS"
        or bool(comparison.get("visibleLeak"))
        or bool(comparison.get("artifactLeak"))
        or not bool(comparison.get("cleanupObserved"))
        or bool(comparison.get("sessionResidueObserved"))
        or not bool(comparison.get("responseShapeMatch"))
    )
    me_anna_sdk_registry.record_backvoice_consult_shadow_comparison(
        workspace,
        comparison=comparison,
        mismatch=mismatch,
        summary=comparison.get("summary") or "",
    )
    return {
        "eligible": True,
        "shadowState": shadow_state,
        "shadowResult": shadow_result,
        "shadowOk": bool(ok),
        "comparison": comparison,
        "mismatch": mismatch,
    }
