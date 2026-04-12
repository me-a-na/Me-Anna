from __future__ import annotations

import json
import pathlib
from datetime import datetime, timezone
from typing import Any

NOTICE_TRUTH_EVENTS_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "notice-truth-events.jsonl"
NOTICE_TRUTH_STATE_REL = pathlib.Path("brain") / "_state" / "lifecycle" / "notice-truth-state.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def parse_iso(value: Any) -> datetime | None:
    raw = coerce_text(value)
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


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


def default_notice_truth_state() -> dict[str, Any]:
    return {
        "kind": "me_anna_notice_truth_state_v1",
        "latestDecision": {},
        "latestSurfaceableDecision": {},
        "summary": "No notice-truth decisions recorded yet.",
        "statePath": str(NOTICE_TRUTH_STATE_REL),
        "eventsPath": str(NOTICE_TRUTH_EVENTS_REL),
        "lastUpdatedAt": "",
    }


def normalize_decision(value: dict[str, Any] | None) -> dict[str, Any]:
    item = value if isinstance(value, dict) else {}
    return {
        "actionId": coerce_text(item.get("actionId")),
        "lane": coerce_text(item.get("lane")) or "unknown",
        "actionClass": coerce_text(item.get("actionClass")) or "unknown",
        "beforePid": max(0, coerce_int(item.get("beforePid"))),
        "afterPid": max(0, coerce_int(item.get("afterPid"))),
        "beforeStartTime": coerce_text(item.get("beforeStartTime")),
        "afterStartTime": coerce_text(item.get("afterStartTime")),
        "proofClass": coerce_text(item.get("proofClass")) or "none",
        "verifiedHealthy": bool(item.get("verifiedHealthy")),
        "noticeTruthClass": coerce_text(item.get("noticeTruthClass")) or "restart_unproven",
        "operatorRequested": bool(item.get("operatorRequested")),
        "closesSurfacedAlert": bool(item.get("closesSurfacedAlert")),
        "surfaceAllowed": bool(item.get("surfaceAllowed")),
        "createdAt": coerce_text(item.get("createdAt")) or now_iso(),
        "summary": normalize_preview(item.get("summary"), 220),
    }


def classify_notice_truth(
    *,
    action_id: str,
    lane: str,
    action_class: str,
    before_pid: int = 0,
    after_pid: int = 0,
    before_start_time: str = "",
    after_start_time: str = "",
    verified_healthy: bool = False,
    explicit_service_transition: bool = False,
    operator_requested: bool = False,
    closes_surfaced_alert: bool = False,
) -> dict[str, Any]:
    before_dt = parse_iso(before_start_time)
    after_dt = parse_iso(after_start_time)
    pid_changed = before_pid > 0 and after_pid > 0 and before_pid != after_pid
    start_time_changed = bool(before_dt and after_dt and before_dt != after_dt)
    proof_class = "pid_changed" if pid_changed else "service_transition" if explicit_service_transition or start_time_changed else "none"
    if not verified_healthy:
        truth_class = "restart_failed"
    elif pid_changed or start_time_changed or explicit_service_transition:
        truth_class = "restart_completed"
    elif action_class in {"guardian_restart", "worker_restart", "daemon_restart"}:
        truth_class = "restart_attempt_finished_without_proven_pid_change"
    else:
        truth_class = "recovery_completed"
    surface_allowed = truth_class in {"restart_completed", "restart_failed"} or operator_requested or closes_surfaced_alert
    summary = {
        "restart_completed": "Restart proof recorded and the lane is healthy.",
        "recovery_completed": "Health recovered without proven process identity change.",
        "restart_attempt_finished_without_proven_pid_change": "Restart attempt finished without proven PID/start-time change, but the lane is healthy.",
        "restart_failed": "The restart/recovery attempt did not restore a healthy lane.",
    }.get(truth_class, "Notice-truth decision recorded.")
    return normalize_decision(
        {
            "actionId": action_id,
            "lane": lane,
            "actionClass": action_class,
            "beforePid": before_pid,
            "afterPid": after_pid,
            "beforeStartTime": before_start_time,
            "afterStartTime": after_start_time,
            "proofClass": proof_class,
            "verifiedHealthy": verified_healthy,
            "noticeTruthClass": truth_class,
            "operatorRequested": operator_requested,
            "closesSurfacedAlert": closes_surfaced_alert,
            "surfaceAllowed": surface_allowed,
            "summary": summary,
            "createdAt": now_iso(),
        }
    )


def load_state(workspace: pathlib.Path) -> dict[str, Any]:
    payload = read_json(workspace / NOTICE_TRUTH_STATE_REL, {})
    state = default_notice_truth_state()
    if isinstance(payload, dict):
        state.update(payload)
    state["statePath"] = str(NOTICE_TRUTH_STATE_REL)
    state["eventsPath"] = str(NOTICE_TRUTH_EVENTS_REL)
    return state


def record_notice_truth(workspace: pathlib.Path, payload: dict[str, Any]) -> dict[str, Any]:
    decision = normalize_decision(payload)
    append_jsonl(workspace / NOTICE_TRUTH_EVENTS_REL, decision)
    state = load_state(workspace)
    state["latestDecision"] = decision
    if bool(decision.get("surfaceAllowed")):
        state["latestSurfaceableDecision"] = decision
    state["summary"] = normalize_preview(
        "%s for %s/%s"
        % (
            coerce_text(decision.get("noticeTruthClass")) or "unknown",
            coerce_text(decision.get("lane")) or "unknown",
            coerce_text(decision.get("actionClass")) or "unknown",
        ),
        220,
    )
    state["lastUpdatedAt"] = coerce_text(decision.get("createdAt")) or now_iso()
    write_json(workspace / NOTICE_TRUTH_STATE_REL, state)
    return {"decision": decision, "state": state}


def notice_truth_summary(state: dict[str, Any] | None) -> dict[str, Any]:
    item = state if isinstance(state, dict) else default_notice_truth_state()
    return {
        "latestDecision": item.get("latestDecision") if isinstance(item.get("latestDecision"), dict) else {},
        "latestSurfaceableDecision": item.get("latestSurfaceableDecision") if isinstance(item.get("latestSurfaceableDecision"), dict) else {},
        "summary": coerce_text(item.get("summary")),
        "updatedAt": coerce_text(item.get("lastUpdatedAt")),
    }
