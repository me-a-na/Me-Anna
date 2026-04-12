from __future__ import annotations

import json
import pathlib
import sqlite3
from typing import Any

import me_anna_sdk_provider_envelope as sdk_envelope


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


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
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def prompt_is_sdk_probe(prompt_preview: Any) -> bool:
    text = coerce_text(prompt_preview)
    if not text:
        return False
    return "[SDK-1 hidden synthetic" in text or "SDK-1 isolated explicit-session probe." in text


def latest_visible_turn_row(workspace: pathlib.Path) -> dict[str, Any]:
    db_path = workspace / "brain" / "_state" / "brain.db"
    if not db_path.exists():
        return {}
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT turn_id, session_key, prompt_preview, visibility_class, updated_at
            FROM turn_plans
            WHERE visibility_class != 'hidden_synthetic'
            ORDER BY updated_at DESC
            LIMIT 1;
            """
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


def visible_probe_rows(workspace: pathlib.Path) -> list[dict[str, Any]]:
    db_path = workspace / "brain" / "_state" / "brain.db"
    if not db_path.exists():
        return []
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT turn_id, session_key, prompt_preview, visibility_class, updated_at
            FROM turn_plans
            WHERE visibility_class != 'hidden_synthetic'
            ORDER BY updated_at DESC;
            """
        ).fetchall()
        return [dict(row) for row in rows if prompt_is_sdk_probe(row["prompt_preview"])]
    finally:
        conn.close()


def _top_level_plan_leak(payload: dict[str, Any]) -> bool:
    plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
    prompt_preview = coerce_text(plan.get("promptPreview")) or coerce_text(plan.get("planSummary"))
    visibility_class = coerce_text(plan.get("visibilityClass")) or coerce_text(plan.get("visibility_class"))
    return bool(prompt_is_sdk_probe(prompt_preview) and visibility_class != "hidden_synthetic")


def _top_level_attribution_leak(payload: dict[str, Any]) -> bool:
    attribution = payload.get("mainRequestAttribution") if isinstance(payload.get("mainRequestAttribution"), dict) else {}
    baggage = coerce_text(attribution.get("baggage"))
    baggage_items = attribution.get("baggageItems") if isinstance(attribution.get("baggageItems"), dict) else {}
    if "SDK-1 hidden synthetic" in baggage and "visibility_class=hidden_synthetic" not in baggage:
        return True
    if baggage_items and coerce_text(baggage_items.get("visibility_class")) not in {"", "hidden_synthetic"}:
        plan = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
        if prompt_is_sdk_probe(plan.get("promptPreview") or plan.get("planSummary")):
            return True
    return False


def visible_probe_artifact_paths(workspace: pathlib.Path) -> list[str]:
    turn_dir = workspace / "brain" / "_state" / "lifecycle" / "turn-state"
    if not turn_dir.exists():
        return []
    paths: list[str] = []
    for path in turn_dir.glob("*.json"):
        text = path.read_text(encoding="utf-8-sig")
        if "[SDK-1 hidden synthetic" not in text and "SDK-1 isolated explicit-session probe." not in text:
            continue
        payload = read_json(path, {})
        if isinstance(payload, dict) and (_top_level_plan_leak(payload) or _top_level_attribution_leak(payload)):
            paths.append(str(path))
    return paths


def artifact_leak_state(workspace: pathlib.Path) -> dict[str, Any]:
    rows = visible_probe_rows(workspace)
    paths = visible_probe_artifact_paths(workspace)
    return {
        "artifactLeak": bool(rows or paths),
        "visibleTurnPlanRows": rows,
        "visibleTurnStatePaths": paths,
    }


def normalize_handshake_guard_state(
    *,
    workspace: pathlib.Path,
    before_latest_turn_id: str,
    main_request_id: str,
    backvoice_request_id: str,
    cleanup_observed: bool,
    session_residue_observed: bool,
) -> dict[str, Any]:
    latest = latest_visible_turn_row(workspace)
    artifact_state = artifact_leak_state(workspace)
    latest_turn_id = coerce_text(latest.get("turn_id"))
    latest_preview = coerce_text(latest.get("prompt_preview"))
    return {
        "visibleLeak": bool(latest_turn_id and latest_turn_id != coerce_text(before_latest_turn_id) and prompt_is_sdk_probe(latest_preview)),
        "artifactLeak": bool(artifact_state.get("artifactLeak")),
        "cleanupObserved": bool(cleanup_observed),
        "sessionResidueObserved": bool(session_residue_observed),
        "beforeLatestTurnId": coerce_text(before_latest_turn_id),
        "afterLatestTurnId": latest_turn_id,
        "providerEnvelopeVersion": sdk_envelope.PROVIDER_ENVELOPE_VERSION,
        "artifactLeakDetails": artifact_state,
        "requestIds": {
            "main": coerce_text(main_request_id),
            "backvoice": coerce_text(backvoice_request_id),
        },
    }


def normalize_backvoice_shadow_compare(
    *,
    workspace: pathlib.Path,
    turn_id: str,
    session_key: str,
    consult_class: str,
    consult_target: str,
    active_consult: dict[str, Any],
    shadow_result: dict[str, Any],
    before_latest_turn_id: str,
    comparison_class: str = "live_shadow",
    scope_session_key: str = "",
    sample_goal_eligible: bool = True,
    sample_cooldown_minutes: int = 5,
    gate_state_at_record: str = "collecting",
) -> dict[str, Any]:
    latest = latest_visible_turn_row(workspace)
    artifact_state = artifact_leak_state(workspace)
    latest_turn_id = coerce_text(latest.get("turn_id"))
    latest_preview = coerce_text(latest.get("prompt_preview"))
    active_result = active_consult.get("selectedResult") if isinstance(active_consult.get("selectedResult"), dict) else {}
    active_dispatch = active_consult.get("dispatch") if isinstance(active_consult.get("dispatch"), dict) else {}
    shadow_status = coerce_text(shadow_result.get("status")).upper() or "FAIL"
    cleanup_observed = bool(shadow_result.get("cleanupObserved"))
    session_residue_observed = bool(shadow_result.get("sessionResidueObserved"))
    visible_leak = bool(latest_turn_id and latest_turn_id != coerce_text(before_latest_turn_id) and prompt_is_sdk_probe(latest_preview))
    artifact_leak = bool(artifact_state.get("artifactLeak"))
    response_shape_match = bool(coerce_text(active_result.get("summary")) or coerce_text(active_dispatch.get("preview"))) == bool(coerce_text(shadow_result.get("summary")) or coerce_text(shadow_result.get("content")))
    comparison = {
        "turnId": coerce_text(turn_id),
        "sessionKey": coerce_text(session_key),
        "consultClass": coerce_text(consult_class),
        "consultTarget": coerce_text(consult_target),
        "comparisonClass": coerce_text(comparison_class) or "live_shadow",
        "scopeSessionKey": coerce_text(scope_session_key),
        "sampleGoalEligible": bool(sample_goal_eligible),
        "sampleCooldownMinutes": max(0, int(sample_cooldown_minutes or 0)),
        "gateStateAtRecord": coerce_text(gate_state_at_record) or "collecting",
        "activeStatus": coerce_text(active_consult.get("status")) or coerce_text(active_result.get("status")) or "unknown",
        "activeProviderRef": coerce_text(active_result.get("providerRef")) or coerce_text(active_consult.get("provider")) or coerce_text(active_dispatch.get("source")),
        "activeLatencyMs": int(active_consult.get("latencyMs") or active_result.get("latencyMs") or 0),
        "activeSummary": coerce_text(active_result.get("summary")) or coerce_text(active_dispatch.get("preview")),
        "shadowStatus": shadow_status,
        "shadowProviderRef": coerce_text(shadow_result.get("providerRef")) or coerce_text(shadow_result.get("providerKind")) or "sdk_backvoice_lane",
        "shadowLatencyMs": int(shadow_result.get("latencyMs") or 0),
        "shadowSummary": coerce_text(shadow_result.get("summary")) or coerce_text(shadow_result.get("content")),
        "visibleLeak": visible_leak,
        "artifactLeak": artifact_leak,
        "cleanupObserved": cleanup_observed,
        "sessionResidueObserved": session_residue_observed,
        "responseShapeMatch": response_shape_match,
        "providerEnvelopeVersion": coerce_text(shadow_result.get("providerEnvelopeVersion")) or "",
        "summary": "",
    }
    mismatch = bool(
        shadow_status != "PASS"
        or visible_leak
        or artifact_leak
        or not cleanup_observed
        or session_residue_observed
        or not response_shape_match
    )
    comparison["summary"] = normalize_preview(
        "ordinary-turn backvoice shadow %s active=%s shadow=%s visibleLeak=%s artifactLeak=%s residue=%s"
        % (
            "mismatch" if mismatch else "pass",
            comparison["activeStatus"],
            shadow_status,
            visible_leak,
            artifact_leak,
            session_residue_observed,
        ),
        220,
    )
    return comparison
