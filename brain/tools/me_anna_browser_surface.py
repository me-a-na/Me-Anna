#!/usr/bin/env python3
"""P18-002 browser evidence surface for ME-ANNA.

This module wraps OpenClaw's browser CLI as controller-owned evidence. It does
not own semantic meaning, speech, approval, account mutation, or action
authority.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json
import shutil
import subprocess


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
BROWSER_SCHEMA_VERSION = "p18.browser_surface.v1"
BROWSER_STATE_REL = Path("brain") / "_state" / "lifecycle" / "browser-surface-state.json"
BROWSER_EVENTS_REL = Path("brain") / "_state" / "lifecycle" / "browser-surface-events.jsonl"
BROWSER_ARTIFACTS_REL = Path("brain") / "_state" / "lifecycle" / "browser-artifacts"

DEFAULT_PROFILE = "me-anna"
FORBIDDEN_DEFAULT_PROFILES = {"user"}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def compact_text(value: Any, max_chars: int = 360) -> str:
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


def resolve_workspace(base_deck: dict[str, Any] | None = None) -> Path:
    base = base_deck if isinstance(base_deck, dict) else {}
    catalog = as_dict(base.get("sourceCatalog"))
    raw = coerce_text(catalog.get("workspace") or base.get("workspaceRoot") or base.get("workspace") or base.get("workspaceDir"))
    return Path(raw).resolve() if raw else WORKSPACE_ROOT


def normalize_profile(profile: Any) -> str:
    text = coerce_text(profile) or DEFAULT_PROFILE
    if text in FORBIDDEN_DEFAULT_PROFILES:
        return DEFAULT_PROFILE
    return text


def openclaw_executable() -> str:
    return shutil.which("openclaw.cmd") or shutil.which("openclaw") or "openclaw"


def openclaw_browser_command(args: list[str], *, profile: str = DEFAULT_PROFILE, timeout_seconds: int = 45) -> dict[str, Any]:
    normalized_profile = normalize_profile(profile)
    if normalized_profile in FORBIDDEN_DEFAULT_PROFILES:
        return {
            "ok": False,
            "blocked": True,
            "command": [openclaw_executable(), "--profile", "fastlane", "browser", "--browser-profile", normalized_profile, *args],
            "exitCode": None,
            "stdoutPreview": "",
            "stderrPreview": "The built-in user browser profile is forbidden by default for ME-ANNA.",
            "parsedJson": {},
        }
    command = [openclaw_executable(), "--profile", "fastlane", "browser", "--json", "--browser-profile", normalized_profile, *args]
    started = now_iso()
    try:
        proc = subprocess.run(
            command,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=max(5, int(timeout_seconds)),
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        parsed: Any = {}
        try:
            parsed = json.loads(stdout) if stdout.strip().startswith(("{", "[")) else {}
        except Exception:
            parsed = {}
        return {
            "ok": proc.returncode == 0,
            "blocked": False,
            "startedAt": started,
            "finishedAt": now_iso(),
            "command": command,
            "commandName": " ".join(args[:1]) if args else "unknown",
            "exitCode": proc.returncode,
            "stdoutPreview": compact_text(stdout, 700),
            "stderrPreview": compact_text(stderr, 700),
            "parsedJson": parsed if isinstance(parsed, (dict, list)) else {},
        }
    except Exception as exc:
        return {
            "ok": False,
            "blocked": False,
            "startedAt": started,
            "finishedAt": now_iso(),
            "command": command,
            "commandName": " ".join(args[:1]) if args else "unknown",
            "exitCode": None,
            "stdoutPreview": "",
            "stderrPreview": compact_text(str(exc), 700),
            "parsedJson": {},
        }


def tabs_from_receipt(receipt: dict[str, Any]) -> list[dict[str, str]]:
    parsed = receipt.get("parsedJson")
    raw_tabs = parsed if isinstance(parsed, list) else as_list(as_dict(parsed).get("tabs"))
    out: list[dict[str, str]] = []
    for raw in raw_tabs:
        tab = raw if isinstance(raw, dict) else {}
        url = coerce_text(tab.get("url"))
        title = coerce_text(tab.get("title") or tab.get("text"))
        target_id = coerce_text(tab.get("id") or tab.get("targetId") or tab.get("pageId"))
        active = bool(tab.get("active") or tab.get("selected") or tab.get("focused"))
        if url or title or target_id:
            out.append({"targetId": target_id, "title": title, "url": url, "active": active})
        if len(out) >= 8:
            break
    return out


def active_tab(tabs: list[dict[str, Any]]) -> dict[str, Any]:
    for tab in tabs:
        if bool(as_dict(tab).get("active")):
            return as_dict(tab)
    return as_dict(tabs[0]) if tabs else {}


def write_artifact(workspace: Path, observation_id: str, suffix: str, text: str) -> str:
    if not text:
        return ""
    rel = BROWSER_ARTIFACTS_REL / f"{observation_id}-{suffix}.txt"
    path = workspace / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(rel)


def browser_observation_id(profile: str, operation: str, source_ref: str = "") -> str:
    seed = {"profile": normalize_profile(profile), "operation": coerce_text(operation), "sourceRef": coerce_text(source_ref), "timeBucket": now_iso()[:16]}
    return "browser_obs_" + stable_hash(seed)[:16]


def collect_browser_observation(
    workspace: Path,
    *,
    operation: str = "status",
    profile: str = DEFAULT_PROFILE,
    url: str = "",
    include_snapshot: bool = False,
    include_screenshot: bool = False,
    source_ref: str = "",
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    workspace = Path(workspace)
    normalized_profile = normalize_profile(profile)
    normalized_operation = coerce_text(operation) or "status"
    observation_id = browser_observation_id(normalized_profile, normalized_operation, source_ref or url)
    receipts: list[dict[str, Any]] = []
    artifact_refs: list[str] = []

    def run(args: list[str], *, timeout: int = timeout_seconds) -> dict[str, Any]:
        receipt = openclaw_browser_command(args, profile=normalized_profile, timeout_seconds=timeout)
        receipts.append(
            {
                "commandName": coerce_text(receipt.get("commandName")),
                "ok": bool(receipt.get("ok")),
                "blocked": bool(receipt.get("blocked")),
                "exitCode": receipt.get("exitCode"),
                "stdoutPreview": compact_text(receipt.get("stdoutPreview"), 420),
                "stderrPreview": compact_text(receipt.get("stderrPreview"), 420),
            }
        )
        return receipt

    if url:
        run(["start"], timeout=timeout_seconds)
        run(["open", url], timeout=timeout_seconds)

    status_receipt = run(["status"], timeout=timeout_seconds)
    tabs_receipt = run(["tabs"], timeout=timeout_seconds)
    tabs = tabs_from_receipt(tabs_receipt)
    current_tab = active_tab(tabs)

    snapshot_ref = ""
    if include_snapshot or url:
        snapshot_receipt = run(["snapshot", "--efficient"], timeout=timeout_seconds)
        snapshot_ref = write_artifact(workspace, observation_id, "snapshot", coerce_text(snapshot_receipt.get("stdoutPreview")))
        if snapshot_ref:
            artifact_refs.append(snapshot_ref)
    screenshot_ref = ""
    if include_screenshot:
        screenshot_receipt = run(["screenshot"], timeout=timeout_seconds)
        screenshot_json = as_dict(screenshot_receipt.get("parsedJson"))
        screenshot_ref = coerce_text(screenshot_json.get("path")) or coerce_text(screenshot_json.get("url")) or compact_text(screenshot_receipt.get("stdoutPreview"), 120)
        if screenshot_ref:
            artifact_refs.append(screenshot_ref)

    status_json = as_dict(status_receipt.get("parsedJson"))
    observation = {
        "kind": "BrowserObservation",
        "schemaVersion": BROWSER_SCHEMA_VERSION,
        "observationId": observation_id,
        "observedAt": now_iso(),
        "profile": normalized_profile,
        "driver": coerce_text(status_json.get("driver")) or "openclaw",
        "transport": coerce_text(status_json.get("transport")),
        "running": bool(status_json.get("running")),
        "cdpReady": bool(status_json.get("cdpReady")),
        "cdpPort": status_json.get("cdpPort"),
        "operation": normalized_operation,
        "requestedUrl": coerce_text(url),
        "activeUrl": coerce_text(current_tab.get("url")),
        "activeTitle": coerce_text(current_tab.get("title")),
        "activeTabId": coerce_text(current_tab.get("targetId")),
        "tabs": tabs,
        "snapshotRef": snapshot_ref,
        "screenshotRef": screenshot_ref,
        "artifactRefs": artifact_refs,
        "commandReceipts": receipts,
        "status": "observed" if any(item.get("ok") for item in receipts) else "unavailable",
        "summary": "",
        "authorityBoundary": "browser_surface is evidence-only; Browser cannot own speech, semantic meaning, approval, or external mutation.",
    }
    if observation["activeUrl"] or observation["activeTitle"]:
        observation["summary"] = f"Browser profile {normalized_profile} has active page {observation['activeTitle'] or '(untitled)'} at {observation['activeUrl'] or '(unknown URL)'}."
    elif observation["running"]:
        observation["summary"] = f"Browser profile {normalized_profile} is running, but no active page summary was available."
    else:
        observation["summary"] = f"Browser profile {normalized_profile} is not running or not ready."
    return persist_observation(workspace, observation)


def load_state(workspace: Path | None = None) -> dict[str, Any]:
    root = Path(workspace) if workspace else WORKSPACE_ROOT
    state = read_json(root / BROWSER_STATE_REL)
    if state:
        return state
    return {
        "kind": "BrowserSurfaceState",
        "schemaVersion": BROWSER_SCHEMA_VERSION,
        "available": False,
        "lastUpdatedAt": "",
        "statePath": str(BROWSER_STATE_REL),
        "eventsPath": str(BROWSER_EVENTS_REL),
        "latestObservation": {},
        "recentObservations": [],
        "summary": "No browser observation has been recorded yet.",
        "authorityBoundary": "browser_surface is evidence-only and cannot mutate accounts or speak.",
    }


def persist_observation(workspace: Path, observation: dict[str, Any]) -> dict[str, Any]:
    item = observation if isinstance(observation, dict) else {}
    previous = load_state(workspace)
    recent = [item]
    for old in as_list(previous.get("recentObservations")):
        if isinstance(old, dict) and coerce_text(old.get("observationId")) != coerce_text(item.get("observationId")):
            recent.append(old)
        if len(recent) >= 8:
            break
    state = {
        "kind": "BrowserSurfaceState",
        "schemaVersion": BROWSER_SCHEMA_VERSION,
        "available": bool(item),
        "lastUpdatedAt": coerce_text(item.get("observedAt")) or now_iso(),
        "statePath": str(BROWSER_STATE_REL),
        "eventsPath": str(BROWSER_EVENTS_REL),
        "latestObservation": item,
        "recentObservations": recent,
        "summary": coerce_text(item.get("summary")),
        "authorityBoundary": "browser_surface is evidence-only and cannot mutate accounts or speak.",
    }
    write_json(workspace / BROWSER_STATE_REL, state)
    append_jsonl(workspace / BROWSER_EVENTS_REL, {"eventType": "browser_observation_recorded", "observation": item})
    return item


def fact(fact_id: str, fact_kind: str, text: str, observation: dict[str, Any], *, confidence: float = 0.9) -> dict[str, Any]:
    return {
        "factId": fact_id,
        "factKind": fact_kind,
        "sourceRole": "controller",
        "sourceSurface": "browser_surface",
        "sourceRef": f"{BROWSER_STATE_REL}#{coerce_text(observation.get('observationId'))}",
        "text": compact_text(text, 520),
        "freshnessClass": "fresh" if observation else "missing",
        "confidence": confidence,
        "answerAllowed": True,
    }


def surface_payload(base_deck: dict[str, Any] | None = None, request: dict[str, Any] | None = None) -> dict[str, Any]:
    base = base_deck if isinstance(base_deck, dict) else {}
    req = request if isinstance(request, dict) else {}
    browser_req = as_dict(req.get("browserOpenRequest"))
    workspace = resolve_workspace(base)
    observation: dict[str, Any]
    if browser_req.get("execute") is False:
        observation = as_dict(load_state(workspace).get("latestObservation"))
    else:
        observation = collect_browser_observation(
            workspace,
            operation=coerce_text(browser_req.get("operation")) or "status",
            profile=coerce_text(browser_req.get("profile")) or DEFAULT_PROFILE,
            url=coerce_text(browser_req.get("url")),
            include_snapshot=bool(browser_req.get("includeSnapshot")),
            include_screenshot=bool(browser_req.get("includeScreenshot")),
            source_ref=coerce_text(browser_req.get("sourceRef")) or coerce_text(base.get("turnId")),
            timeout_seconds=int(browser_req.get("timeoutSeconds") or 60),
        )
    facts: list[dict[str, Any]] = []
    if observation:
        facts.extend(
            [
                fact("browser:profile", "browser_profile", f"Browser evidence uses profile {observation.get('profile')} with driver={observation.get('driver')} transport={observation.get('transport')}.", observation),
                fact("browser:status", "browser_status", f"Browser running={observation.get('running')} cdpReady={observation.get('cdpReady')} status={observation.get('status')}.", observation),
                fact("browser:active_page", "browser_active_page", f"Active browser page title={observation.get('activeTitle') or 'unknown'} url={observation.get('activeUrl') or 'unknown'}.", observation),
                fact("browser:tabs", "browser_tabs", f"Browser tab count={len(as_list(observation.get('tabs')))}.", observation),
                fact("browser:login_boundary", "browser_login_boundary", "Login/account state is bounded to the isolated me-anna browser profile; credentials are not stored in ME-ANNA memory, doctrine, repo files, or logs.", observation, confidence=1.0),
            ]
        )
        if coerce_text(observation.get("snapshotRef")):
            facts.append(fact("browser:snapshot", "browser_snapshot_ref", f"Snapshot artifact ref: {observation.get('snapshotRef')}.", observation))
        if coerce_text(observation.get("screenshotRef")):
            facts.append(fact("browser:screenshot", "browser_screenshot_ref", f"Screenshot receipt ref: {observation.get('screenshotRef')}.", observation))
        facts.append(fact("browser:command_receipts", "browser_command_receipts", f"Browser command receipts recorded={len(as_list(observation.get('commandReceipts')))}.", observation))
    else:
        facts.append(
            {
                "factId": "browser:limitation",
                "factKind": "surface_limitation",
                "sourceRole": "controller",
                "sourceSurface": "browser_surface",
                "sourceRef": str(BROWSER_STATE_REL),
                "text": "No browser observation is available.",
                "freshnessClass": "missing",
                "confidence": 1.0,
                "answerAllowed": True,
            }
        )
    payload = {
        "surfaceId": "browser_surface",
        "available": bool(observation),
        "freshnessClass": "fresh" if observation else "missing",
        "sourceStateRefs": [str(BROWSER_STATE_REL), str(BROWSER_EVENTS_REL)],
        "summary": compact_text(as_dict(observation).get("summary") or "No browser observation is available.", 620),
        "facts": facts,
        "omittedRefs": [*as_list(as_dict(observation).get("artifactRefs")), "browser:commandReceipts[*].stdoutPreview/raw"] if observation else [],
        "claimBoundary": "browser_surface supports interactive browser-state claims only; account mutation requires external_action_surface and explicit approval.",
    }
    payload["payloadSize"] = payload_size(payload)
    return payload


__all__ = [
    "BROWSER_SCHEMA_VERSION",
    "BROWSER_STATE_REL",
    "BROWSER_EVENTS_REL",
    "collect_browser_observation",
    "load_state",
    "openclaw_browser_command",
    "surface_payload",
]
