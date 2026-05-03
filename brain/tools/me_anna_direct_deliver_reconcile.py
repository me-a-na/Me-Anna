#!/usr/bin/env python3
"""P18-002e direct Telegram deliver reconciliation for ME-ANNA.

This module separates OpenClaw CLI command status from controller-visible
Telegram delivery truth. It is transport/provenance evidence only; it does not
own semantic meaning, speech, memory, doctrine, browser actions, or account
authority.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
import argparse
import hashlib
import json
import shutil
import subprocess
import time

import me_anna_visible_transcript_ledger as visible_ledger


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = "p18.direct_deliver_reconcile.v1"
STATE_REL = Path("brain") / "_state" / "lifecycle" / "direct-deliver-reconcile-state.json"
EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "direct-deliver-reconcile-events.jsonl"
TURN_STATE_DIR_REL = Path("brain") / "_state" / "lifecycle" / "turn-state"
DEFAULT_REPLY_TO = "685428367"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: Any) -> datetime | None:
    text = coerce_text(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception:
        return None


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def coerce_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return int(default)


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 420) -> str:
    text = " ".join(coerce_text(value).split())
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - 12)].rstrip() + " [omitted]"


def stable_hash(value: Any) -> str:
    try:
        text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    except Exception:
        text = coerce_text(value)
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def text_sha256(value: Any) -> str:
    return hashlib.sha256(coerce_text(value).encode("utf-8", errors="replace")).hexdigest()


def payload_size(value: Any) -> dict[str, int]:
    text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return {"chars": len(text), "approxTokens": max(1, len(text) // 4) if text else 0}


def read_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}
    return {}


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n")


def resolve_workspace(raw: Any = None) -> Path:
    text = coerce_text(raw)
    return Path(text).resolve() if text else WORKSPACE_ROOT


def openclaw_executable() -> str:
    return shutil.which("openclaw.cmd") or shutil.which("openclaw") or "openclaw"


def sanitized_command(command: list[str], prompt_hash: str) -> list[str]:
    out: list[str] = []
    skip_next = False
    for item in command:
        if skip_next:
            out.append(f"<prompt:{prompt_hash[:12]}>")
            skip_next = False
            continue
        out.append(item)
        if item == "--message":
            skip_next = True
    return out


def direct_deliver_command(
    *,
    session_id: str,
    prompt: str,
    reply_to: str = DEFAULT_REPLY_TO,
    timeout_seconds: int = 300,
    profile: str = "fastlane",
) -> list[str]:
    return [
        openclaw_executable(),
        "--profile",
        profile,
        "agent",
        "--deliver",
        "--channel",
        "telegram",
        "--reply-channel",
        "telegram",
        "--reply-to",
        reply_to,
        "--session-id",
        session_id,
        "--message",
        prompt,
        "--thinking",
        "xhigh",
        "--json",
        "--timeout",
        str(max(1, int(timeout_seconds))),
    ]


def classify_cli_failure(exit_code: Any, stdout: str = "", stderr: str = "", exception_text: str = "") -> str:
    if exit_code == 0 and not exception_text:
        return "success"
    haystack = f"{stdout}\n{stderr}\n{exception_text}".lower()
    if "session" in haystack and ("lock" in haystack or "locked" in haystack):
        return "session_lock"
    if "gateway" in haystack and "timeout" in haystack:
        return "gateway_timeout"
    if "timed out" in haystack or "timeout" in haystack:
        return "cli_timeout"
    if exception_text:
        return "cli_exception"
    return "cli_failed"


def execute_direct_deliver(command: list[str], *, timeout_seconds: int) -> dict[str, Any]:
    started = now_iso()
    try:
        proc = subprocess.run(
            command,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=max(10, int(timeout_seconds) + 90),
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        return {
            "startedAt": started,
            "finishedAt": now_iso(),
            "exitCode": proc.returncode,
            "cliFailureClass": classify_cli_failure(proc.returncode, stdout, stderr),
            "stdoutHash": text_sha256(stdout),
            "stderrHash": text_sha256(stderr),
            "stdoutPreview": compact_text(stdout, 500),
            "stderrPreview": compact_text(stderr, 500),
        }
    except Exception as exc:
        text = str(exc)
        return {
            "startedAt": started,
            "finishedAt": now_iso(),
            "exitCode": None,
            "cliFailureClass": classify_cli_failure(None, exception_text=text),
            "stdoutHash": "",
            "stderrHash": text_sha256(text),
            "stdoutPreview": "",
            "stderrPreview": compact_text(text, 500),
        }


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / STATE_REL)
    if state:
        return state
    return {
        "kind": "DirectDeliverReconcileState",
        "schemaVersion": SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "latestRunId": "",
        "runsById": {},
        "recentRuns": [],
        "summary": "No direct deliver reconcile runs recorded yet.",
        "authorityBoundary": "Direct deliver reconcile is transport/provenance evidence only.",
    }


def save_state(workspace: Path, run: dict[str, Any]) -> dict[str, Any]:
    state = load_state(workspace)
    runs = as_dict(state.get("runsById"))
    persisted_run = public_run(run)
    run_id = coerce_text(persisted_run.get("runId"))
    if run_id:
        runs[run_id] = persisted_run
    recent = sorted(
        [item for item in runs.values() if isinstance(item, dict)],
        key=lambda item: coerce_text(item.get("updatedAt") or item.get("createdAt")),
        reverse=True,
    )[:20]
    latest = persisted_run if run_id else (recent[0] if recent else {})
    out = {
        "kind": "DirectDeliverReconcileState",
        "schemaVersion": SCHEMA_VERSION,
        "available": bool(recent),
        "lastUpdatedAt": coerce_text(as_dict(latest).get("updatedAt")) or now_iso(),
        "statePath": str(STATE_REL),
        "eventsPath": str(EVENTS_REL),
        "latestRunId": coerce_text(as_dict(latest).get("runId")),
        "runsById": runs,
        "recentRuns": recent,
        "summary": compact_text(as_dict(latest).get("summary") or "Direct deliver reconcile state updated.", 620),
        "authorityBoundary": "Direct deliver reconcile is transport/provenance evidence only.",
    }
    write_json(workspace / STATE_REL, out)
    append_jsonl(workspace / EVENTS_REL, {"event": "direct_deliver_reconcile_update", "recordedAt": now_iso(), "run": compact_run_for_event(persisted_run)})
    return out


def public_run(run: dict[str, Any]) -> dict[str, Any]:
    out = {key: value for key, value in (run if isinstance(run, dict) else {}).items() if key not in {"_prompt", "prompt"}}
    return out


def compact_run_for_event(run: dict[str, Any]) -> dict[str, Any]:
    return {
        "runId": coerce_text(run.get("runId")),
        "sessionId": coerce_text(run.get("sessionId")),
        "turnId": coerce_text(run.get("turnId")),
        "cliExitCode": run.get("cliExitCode"),
        "cliFailureClass": coerce_text(run.get("cliFailureClass")),
        "reconcileStatus": coerce_text(run.get("reconcileStatus")),
        "deliveryMessageId": coerce_text(run.get("deliveryMessageId")),
        "updatedAt": coerce_text(run.get("updatedAt")),
    }


def latest_delivery_frame(workspace: Path) -> dict[str, Any]:
    rows = visible_ledger.read_jsonl(workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
    for item in reversed(rows):
        frame = item if isinstance(item, dict) else {}
        if coerce_text(frame.get("speaker")) != "me_anna":
            continue
        if coerce_text(frame.get("channel")) != "telegram":
            continue
        delivery_id = coerce_text(frame.get("deliveryMessageId")) or coerce_text(frame.get("messageId"))
        if delivery_id:
            return frame
    return {}


def load_turn_state(workspace: Path, turn_id: str) -> dict[str, Any]:
    return read_json(workspace / TURN_STATE_DIR_REL / f"{coerce_text(turn_id) or 'unknown-turn'}.json")


def frames_for_turn(workspace: Path, turn_id: str) -> list[dict[str, Any]]:
    rows = visible_ledger.read_jsonl(workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
    return [item for item in rows if isinstance(item, dict) and coerce_text(item.get("turnId")) == turn_id]


def find_candidate_turn_ids(workspace: Path, *, prompt: str, prompt_hash: str = "", turn_id: str = "", since_iso: str = "") -> list[str]:
    if coerce_text(turn_id):
        return [coerce_text(turn_id)]
    prompt_text = coerce_text(prompt)
    expected_hash = coerce_text(prompt_hash)
    if not prompt_text and not expected_hash:
        return []
    since_dt = parse_iso(since_iso)
    rows = visible_ledger.read_jsonl(workspace / visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL)
    candidates: list[tuple[str, str]] = []
    for item in rows:
        frame = item if isinstance(item, dict) else {}
        if coerce_text(frame.get("speaker")) != "operator":
            continue
        frame_text = coerce_text(frame.get("visibleText"))
        if prompt_text and frame_text != prompt_text:
            continue
        if not prompt_text and expected_hash and text_sha256(frame_text) != expected_hash:
            continue
        created = parse_iso(frame.get("createdAt"))
        if since_dt and created and created < since_dt - timedelta(minutes=2):
            continue
        tid = coerce_text(frame.get("turnId"))
        if tid:
            candidates.append((coerce_text(frame.get("createdAt")), tid))
    if candidates:
        return [tid for _, tid in sorted(candidates, reverse=True)]
    state_dir = workspace / TURN_STATE_DIR_REL
    if state_dir.exists():
        for path in sorted(state_dir.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True)[:80]:
            payload = read_json(path)
            text = coerce_text(payload.get("promptText"))
            if prompt_text and prompt_text not in text:
                continue
            if not prompt_text and expected_hash and text_sha256(text) != expected_hash:
                continue
            candidates.append((coerce_text(payload.get("createdAt") or payload.get("sourceMessageTimestamp")), path.stem))
    return [tid for _, tid in candidates]


def validation_summary(bundle: dict[str, Any]) -> dict[str, str]:
    trace = as_dict(bundle.get("turnExperienceTrace"))
    validation = as_dict(trace.get("validationTrace"))
    return {
        "visibleValidation": coerce_text(as_dict(bundle.get("visibleAnswerValidation")).get("status") or validation.get("visibleStatus")),
        "shadowValidation": coerce_text(validation.get("shadowStatus")),
        "universalValidation": coerce_text(as_dict(bundle.get("universalTurnContractValidation")).get("status") or validation.get("universalStatus")),
    }


def delivery_truth_for_turn(workspace: Path, turn_id: str, *, prompt_hash: str = "", expected_prompt: str = "") -> dict[str, Any]:
    bundle = load_turn_state(workspace, turn_id)
    frames = frames_for_turn(workspace, turn_id)
    expected = coerce_text(expected_prompt)
    prompt_match = "not_checked"
    if expected:
        operator_match = any(coerce_text(frame.get("speaker")) == "operator" and coerce_text(frame.get("visibleText")) == expected for frame in frames)
        state_prompt = coerce_text(bundle.get("promptText"))
        prompt_match = "match" if operator_match or expected in state_prompt else "mismatch"
    me_frames = [item for item in frames if coerce_text(item.get("speaker")) == "me_anna"]
    contract = as_dict(bundle.get("finalVisibleOutputSourceContract"))
    contract_text = coerce_text(contract.get("text"))
    delivered_me_frames = [
        frame
        for frame in me_frames
        if coerce_text(frame.get("deliveryMessageId")) or coerce_text(frame.get("messageId"))
    ]
    exact_delivered_frames = [
        frame
        for frame in delivered_me_frames
        if contract_text and coerce_text(frame.get("visibleText")) == contract_text
    ]
    # A stale undelivered visible frame can exist before the message_sent hook
    # appends the real delivered frame. Reconcile against delivered exact text
    # first, then latest delivered, then latest frame as pending evidence.
    latest_me = (
        exact_delivered_frames[-1]
        if exact_delivered_frames
        else delivered_me_frames[-1]
        if delivered_me_frames
        else me_frames[-1]
        if me_frames
        else {}
    )
    frame_text = coerce_text(latest_me.get("visibleText"))
    text_match = True
    text_match_status = "not_checkable"
    if contract_text and frame_text:
        text_match = contract_text == frame_text
        text_match_status = "match" if text_match else "mismatch"
    delivery_id = (
        coerce_text(bundle.get("deliveryMessageId"))
        or coerce_text(bundle.get("telegramDeliveryMessageId"))
        or coerce_text(as_dict(bundle.get("telegramDeliveryReceipt")).get("deliveryMessageId"))
        or coerce_text(latest_me.get("deliveryMessageId"))
        or coerce_text(latest_me.get("messageId"))
    )
    delivered_at = (
        coerce_text(as_dict(bundle.get("telegramDeliveryReceipt")).get("deliveredAt"))
        or coerce_text(bundle.get("telegramSendCompletedAt"))
        or coerce_text(latest_me.get("deliveryReceiptAt"))
    )
    out = {
        "turnId": turn_id,
        "sessionKey": coerce_text(bundle.get("sessionKey") or latest_me.get("sessionKey")),
        "promptHash": prompt_hash,
        "deliveryMessageId": delivery_id,
        "deliveredAt": delivered_at,
        "sourceMessageId": coerce_text(latest_me.get("sourceMessageId") or bundle.get("sourceMessageId")),
        "finalVisibleTextSha256": text_sha256(contract_text) if contract_text else "",
        "ledgerTextSha256": text_sha256(frame_text) if frame_text else "",
        "textMatchStatus": text_match_status,
        "promptMatchStatus": prompt_match,
        "frameFound": bool(latest_me),
        "turnStateFound": bool(bundle),
        "sourceRefs": [
            f"{TURN_STATE_DIR_REL}/{turn_id}.json" if bundle else "",
            f"{visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL}#{turn_id}" if frames else "",
        ],
    }
    out.update(validation_summary(bundle))
    if prompt_match == "mismatch":
        out["truthStatus"] = "turn_prompt_mismatch"
    elif not text_match and delivery_id:
        out["truthStatus"] = "delivery_receipt_text_mismatch"
    elif delivery_id:
        out["truthStatus"] = "delivered"
    elif latest_me or bundle:
        out["truthStatus"] = "delivery_receipt_missing"
    else:
        out["truthStatus"] = "turn_not_found"
    return out


def reconcile_run(workspace: Path, run: dict[str, Any]) -> dict[str, Any]:
    item = dict(run)
    prompt = coerce_text(item.get("_prompt") or item.get("prompt"))
    prompt_hash = coerce_text(item.get("promptHash")) or text_sha256(prompt)
    item["promptHash"] = prompt_hash
    candidates = find_candidate_turn_ids(
        workspace,
        prompt=prompt,
        prompt_hash=prompt_hash,
        turn_id=coerce_text(item.get("turnId")),
        since_iso=coerce_text(item.get("createdAt")),
    )
    truth: dict[str, Any] = {}
    for turn_id in candidates:
        candidate = delivery_truth_for_turn(workspace, turn_id, prompt_hash=prompt_hash, expected_prompt=prompt)
        if candidate.get("truthStatus") == "turn_prompt_mismatch":
            continue
        if candidate.get("truthStatus") in {"delivered", "delivery_receipt_text_mismatch"}:
            truth = candidate
            break
        if not truth:
            truth = candidate
    cli_failure = coerce_text(item.get("cliFailureClass")) or "not_run"
    cli_exit = item.get("cliExitCode")
    truth_status = coerce_text(truth.get("truthStatus"))
    if truth_status == "delivery_receipt_text_mismatch":
        reconcile_status = "delivery_receipt_text_mismatch"
    elif truth_status == "delivered":
        reconcile_status = "delivered_before_cli_return" if cli_failure == "success" and cli_exit == 0 else "delivered_after_cli_timeout" if cli_failure in {"cli_timeout", "gateway_timeout", "session_lock", "cli_exception"} else "delivered_after_cli_failure"
    elif truth_status == "delivery_receipt_missing":
        reconcile_status = "delivery_receipt_missing"
    else:
        reconcile_status = "session_lock_no_turn_created" if cli_failure in {"session_lock", "gateway_timeout"} else "cli_failed_no_delivery"
    item.update(
        {
            "updatedAt": now_iso(),
            "turnId": coerce_text(truth.get("turnId") or item.get("turnId")),
            "sessionKey": coerce_text(truth.get("sessionKey") or item.get("sessionKey")),
            "reconcileStatus": reconcile_status,
            "deliveryMessageId": coerce_text(truth.get("deliveryMessageId")),
            "deliveredAt": coerce_text(truth.get("deliveredAt")),
            "visibleValidation": coerce_text(truth.get("visibleValidation")),
            "shadowValidation": coerce_text(truth.get("shadowValidation")),
            "universalValidation": coerce_text(truth.get("universalValidation")),
            "textMatchStatus": coerce_text(truth.get("textMatchStatus")),
            "promptMatchStatus": coerce_text(truth.get("promptMatchStatus")),
            "sourceMessageId": coerce_text(truth.get("sourceMessageId")),
            "sourceRefs": [ref for ref in as_list(truth.get("sourceRefs")) if coerce_text(ref)],
            "boundary": "CLI command status is separate from controller-visible Telegram delivery truth; this is transport evidence only.",
        }
    )
    item["summary"] = summary_for_run(item, reconcile_status)
    return item


def resume_reconcile_run(
    workspace: Path,
    *,
    run_id: str,
    prompt: str = "",
    turn_id: str = "",
    reconcile_seconds: int = 300,
    poll_interval_seconds: float = 5.0,
) -> dict[str, Any]:
    state = load_state(workspace)
    runs = as_dict(state.get("runsById"))
    original = as_dict(runs.get(coerce_text(run_id)))
    if not original:
        return {
            "kind": "DirectDeliverReconcileRun",
            "schemaVersion": SCHEMA_VERSION,
            "runId": coerce_text(run_id),
            "updatedAt": now_iso(),
            "reconcileStatus": "run_not_found",
            "summary": "Direct deliver reconcile run was not found; no prompt was resent.",
            "boundary": "Resume reconciliation never re-sends the prompt; it only rereads controller-visible delivery truth.",
        }
    run = dict(original)
    if prompt:
        run["_prompt"] = prompt
        run["promptHash"] = text_sha256(prompt)
    if turn_id:
        run["turnId"] = coerce_text(turn_id)
    run["resumeStartedAt"] = now_iso()
    run["resumeCount"] = coerce_int(run.get("resumeCount"), 0) + 1
    run["reconcileMode"] = "resume_controller_truth_only"
    deadline = datetime.now(timezone.utc) + timedelta(seconds=max(0, int(reconcile_seconds)))
    while True:
        run = reconcile_run(workspace, run)
        run["resumeFinishedAt"] = now_iso()
        save_state(workspace, run)
        if coerce_text(run.get("reconcileStatus")) in {
            "delivered_before_cli_return",
            "delivered_after_cli_timeout",
            "delivered_after_cli_failure",
            "delivery_receipt_text_mismatch",
        }:
            break
        if datetime.now(timezone.utc) >= deadline:
            break
        time.sleep(max(0.5, float(poll_interval_seconds)))
    return public_run(run)


def summary_for_run(run: dict[str, Any], status: str) -> str:
    delivery_id = coerce_text(run.get("deliveryMessageId"))
    cli_failure = coerce_text(run.get("cliFailureClass"))
    if delivery_id:
        return f"Direct deliver reconcile status={status}; Telegram deliveryMessageId={delivery_id}; cliFailureClass={cli_failure or 'unknown'}."
    return f"Direct deliver reconcile status={status}; cliFailureClass={cli_failure or 'unknown'}; no matching delivered Telegram receipt yet."


def run_direct_deliver_reconcile(
    workspace: Path,
    *,
    session_id: str,
    prompt: str,
    reply_to: str = DEFAULT_REPLY_TO,
    timeout_seconds: int = 300,
    reconcile_seconds: int = 180,
    poll_interval_seconds: float = 5.0,
    execute_cli: bool = True,
    turn_id: str = "",
) -> dict[str, Any]:
    created = now_iso()
    prompt_hash = text_sha256(prompt)
    run_id = "ddr-" + stable_hash({"sessionId": session_id, "promptHash": prompt_hash, "createdAt": created})[:16]
    command = direct_deliver_command(session_id=session_id, prompt=prompt, reply_to=reply_to, timeout_seconds=timeout_seconds)
    run = {
        "kind": "DirectDeliverReconcileRun",
        "schemaVersion": SCHEMA_VERSION,
        "runId": run_id,
        "createdAt": created,
        "updatedAt": created,
        "sessionId": session_id,
        "sessionKey": "agent:main:main",
        "turnId": coerce_text(turn_id),
        "replyTo": reply_to,
        "promptHash": prompt_hash,
        "_prompt": prompt,
        "promptPreview": compact_text(prompt, 220),
        "sanitizedCommand": sanitized_command(command, prompt_hash),
        "cliExitCode": None,
        "cliFailureClass": "not_run",
        "reconcileStatus": "pending",
        "deliveryMessageId": "",
        "authorityBoundary": "direct deliver reconcile is transport/provenance evidence only",
    }
    if execute_cli:
        receipt = execute_direct_deliver(command, timeout_seconds=timeout_seconds)
        run.update(
            {
                "cliStartedAt": receipt.get("startedAt"),
                "cliFinishedAt": receipt.get("finishedAt"),
                "cliExitCode": receipt.get("exitCode"),
                "cliFailureClass": coerce_text(receipt.get("cliFailureClass")),
                "cliStdoutHash": coerce_text(receipt.get("stdoutHash")),
                "cliStderrHash": coerce_text(receipt.get("stderrHash")),
                "cliStdoutPreview": compact_text(receipt.get("stdoutPreview"), 320),
                "cliStderrPreview": compact_text(receipt.get("stderrPreview"), 320),
            }
        )
    deadline = datetime.now(timezone.utc) + timedelta(seconds=max(0, int(reconcile_seconds)))
    while True:
        run = reconcile_run(workspace, run)
        save_state(workspace, run)
        if coerce_text(run.get("reconcileStatus")) in {
            "delivered_before_cli_return",
            "delivered_after_cli_timeout",
            "delivered_after_cli_failure",
            "delivery_receipt_text_mismatch",
        }:
            break
        if datetime.now(timezone.utc) >= deadline:
            break
        time.sleep(max(0.5, float(poll_interval_seconds)))
    return public_run(run)


def fact(fact_id: str, fact_kind: str, text: str, source_ref: str, *, freshness: str = "current_state", confidence: float = 0.9) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "factKind": fact_kind,
        "sourceRole": "controller",
        "sourceSurface": "delivery_receipt_surface",
        "sourceRef": source_ref,
        "text": compact_text(text, 620),
        "freshnessClass": freshness,
        "confidence": confidence,
        "answerAllowed": True,
    }


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    catalog = as_dict(base.get("sourceCatalog"))
    workspace = resolve_workspace(catalog.get("workspace") or base.get("workspaceRoot") or base.get("workspace"))
    state = load_state(workspace)
    latest_run = as_dict(as_dict(state.get("runsById")).get(coerce_text(state.get("latestRunId"))))
    latest_frame = latest_delivery_frame(workspace)
    facts: list[dict[str, Any]] = []
    if latest_frame:
        delivery_id = coerce_text(latest_frame.get("deliveryMessageId") or latest_frame.get("messageId"))
        facts.append(
            fact(
                "delivery_receipt:latest",
                "delivery_latest",
                f"Latest Telegram ME-ANNA delivery receipt id={delivery_id} turnId={latest_frame.get('turnId')} channel={latest_frame.get('channel')}.",
                f"{visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL}#{coerce_text(latest_frame.get('turnId'))}",
                confidence=0.96,
            )
        )
        source_id = coerce_text(latest_frame.get("sourceMessageId"))
        if source_id:
            facts.append(
                fact(
                    "delivery_receipt:source_message_id",
                    "delivery_source_message_id",
                    f"Delivery receipt preserved previous internal sourceMessageId={source_id}.",
                    f"{visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL}#{coerce_text(latest_frame.get('turnId'))}",
                    confidence=0.94,
                )
            )
    if latest_run:
        status = coerce_text(latest_run.get("reconcileStatus"))
        run_ref = f"{STATE_REL}#{coerce_text(latest_run.get('runId'))}"
        facts.append(
            fact(
                "delivery_receipt:text_match",
                "delivery_text_match",
                f"Direct deliver reconcile textMatchStatus={latest_run.get('textMatchStatus') or 'not_checkable'} status={status}.",
                run_ref,
                confidence=0.95,
            )
        )
        if status == "delivered_after_cli_timeout":
            facts.append(
                fact(
                    "delivery_receipt:late_after_cli_timeout",
                    "delivery_late_after_cli_timeout",
                    f"CLI reported {latest_run.get('cliFailureClass')}, but controller-visible Telegram receipt later proved deliveryMessageId={latest_run.get('deliveryMessageId')}.",
                    run_ref,
                    confidence=0.97,
                )
            )
        if status == "delivery_receipt_missing":
            facts.append(
                fact(
                    "delivery_receipt:missing_message_id",
                    "delivery_missing_message_id",
                    "A matching turn exists but no numeric Telegram delivery message id is available.",
                    run_ref,
                    freshness="limitation",
                    confidence=1.0,
                )
            )
    if not facts:
        facts.append(
            fact(
                "delivery_receipt:limitation",
                "surface_limitation",
                "No controller-visible Telegram delivery receipt evidence is available yet.",
                str(STATE_REL),
                freshness="missing",
                confidence=1.0,
            )
        )
    payload = {
        "surfaceId": "delivery_receipt_surface",
        "available": bool(latest_frame or latest_run),
        "freshnessClass": "fresh" if latest_frame or latest_run else "missing",
        "sourceStateRefs": [
            str(STATE_REL),
            str(EVENTS_REL),
            str(visible_ledger.VISIBLE_TRANSCRIPT_LEDGER_REL),
            str(TURN_STATE_DIR_REL),
        ],
        "summary": compact_text(as_dict(latest_run).get("summary") or (facts[0].get("text") if facts else ""), 620),
        "facts": facts,
        "omittedRefs": ["direct_deliver_reconcile:cli_stdout_stderr_full", "direct_deliver_reconcile:events_jsonl", "visible_transcript_ledger:full_rows"],
        "claimBoundary": "Delivery receipts prove transport identity only; they do not prove semantic correctness or own speech.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="ME-ANNA P18-002e direct deliver reconcile")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    run.add_argument("--session-id", required=True)
    run.add_argument("--message", required=True)
    run.add_argument("--reply-to", default=DEFAULT_REPLY_TO)
    run.add_argument("--timeout", type=int, default=300)
    run.add_argument("--reconcile-seconds", type=int, default=180)
    run.add_argument("--poll-interval", type=float, default=5.0)
    run.add_argument("--turn-id", default="")
    run.add_argument("--no-cli", action="store_true")
    resume = sub.add_parser("resume")
    resume.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    resume.add_argument("--run-id", required=True)
    resume.add_argument("--message", default="")
    resume.add_argument("--turn-id", default="")
    resume.add_argument("--reconcile-seconds", type=int, default=300)
    resume.add_argument("--poll-interval", type=float, default=5.0)
    surface = sub.add_parser("surface")
    surface.add_argument("--workspace", default=str(WORKSPACE_ROOT))
    args = parser.parse_args()
    workspace = resolve_workspace(getattr(args, "workspace", ""))
    if args.command == "run":
        result = run_direct_deliver_reconcile(
            workspace,
            session_id=args.session_id,
            prompt=args.message,
            reply_to=args.reply_to,
            timeout_seconds=args.timeout,
            reconcile_seconds=args.reconcile_seconds,
            poll_interval_seconds=args.poll_interval,
            execute_cli=not args.no_cli,
            turn_id=args.turn_id,
        )
    elif args.command == "resume":
        result = resume_reconcile_run(
            workspace,
            run_id=args.run_id,
            prompt=args.message,
            turn_id=args.turn_id,
            reconcile_seconds=args.reconcile_seconds,
            poll_interval_seconds=args.poll_interval,
        )
    else:
        result = surface_payload({"sourceCatalog": {"workspace": str(workspace)}})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if coerce_text(result.get("reconcileStatus")) not in {"delivery_receipt_text_mismatch", "cli_failed_no_delivery", "session_lock_no_turn_created", "run_not_found"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
