#!/usr/bin/env python3
"""Self-tests for the one-shot backvoice drain path and singleton lock."""

from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any

import backvoice_worker
import me_anna_ctl


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def make_workspace() -> pathlib.Path:
    root = pathlib.Path(tempfile.mkdtemp(prefix="me_anna_backvoice_drain_"))
    workspace = root / "workspace"
    (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
    (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    write_json(workspace / backvoice_worker.POLICY_REL, backvoice_worker.default_policy())
    return workspace


def fake_dispatch(_: pathlib.Path, request: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    transport = policy.get("transport") if isinstance(policy.get("transport"), dict) else {}
    return {
        "kind": backvoice_worker.WORKER_REPLY_KIND,
        "requestId": request["requestId"],
        "createdAt": backvoice_worker.now_iso(),
        "completedAt": backvoice_worker.now_iso(),
        "status": "PASS",
        "available": True,
        "workerHealthClass": "ready",
        "causeClass": "",
        "summary": "Bounded backvoice drain reply.",
        "reason": "ok",
        "nextAction": "continue",
        "confidence": 0.87,
        "latencyMs": 15,
        "retryAfterSeconds": 0,
        "providerRef": str(transport.get("providerRef") or "openai-codex"),
        "providerLabel": str(transport.get("providerLabel") or "codex"),
        "authProfileRef": str(transport.get("authProfileRef") or "fastlane-backvoice"),
        "mainProfileRef": str(transport.get("mainProfile") or "fastlane"),
        "backvoiceProfileRef": str(transport.get("backvoiceProfile") or "fastlane-backvoice"),
        "runtimeRoot": str(transport.get("runtimeRoot") or ""),
        "artifactPaths": [],
        "evidencePaths": [],
        "router": {},
        "headvoiceLatest": {},
        "thinkingLevel": str(request.get("thinkingLevel") or ""),
    }


def main() -> int:
    workspace = make_workspace()
    original_dispatch = backvoice_worker.dispatch_request
    backvoice_worker.dispatch_request = fake_dispatch
    try:
        result = me_anna_ctl.dispatch_backvoice_request_once(
            workspace,
            prompt="Who are you?",
            advisory_prompt="bounded advisory prompt",
            source="backvoice_drain_selftest",
            session_key="selftest-session",
            turn_id="turn-1",
            turn_mode="interactive_plan",
            authority_class="safe_prepare",
            consult_class="wake_review",
            consult_target="backvoice",
            timeout_seconds=30,
            reasoning_effort="xhigh",
        )
        reply = result["reply"]
        assert_true(isinstance(reply, dict) and bool(reply.get("available")), "direct drain should produce a reply")
        assert_true(str(reply.get("thinkingLevel")) == "xhigh", "requested reasoning effort should be preserved on the reply")
        request_id = str(result["request"]["requestId"])
        request_payload = json.loads(
            (workspace / "brain" / "_state" / "lifecycle" / "backvoice-requests" / f"{request_id}.json").read_text(encoding="utf-8")
        )
        reply_payload = json.loads(
            (workspace / "brain" / "_state" / "lifecycle" / "backvoice-replies" / f"{request_id}.json").read_text(encoding="utf-8")
        )
        assert_true(str(request_payload.get("status")) == "completed", "request artifact should be finalized")
        assert_true(str(request_payload.get("thinkingLevel")) == "xhigh", "request artifact should keep the requested reasoning effort")
        assert_true(str(reply_payload.get("thinkingLevel")) == "xhigh", "reply artifact should keep the requested reasoning effort")

        lock_path = workspace / me_anna_ctl.BACKVOICE_DRAIN_LOCK_REL
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock_path.write_text(json.dumps({"pid": os.getpid(), "createdAt": me_anna_ctl.now_iso()}), encoding="utf-8")
        locked = me_anna_ctl.dispatch_backvoice_request_once(
            workspace,
            prompt="What are we to each other?",
            advisory_prompt="bounded advisory prompt",
            source="backvoice_drain_selftest.locked",
            session_key="selftest-session",
            turn_id="turn-2",
            turn_mode="interactive_plan",
            authority_class="safe_prepare",
            consult_class="wake_review",
            consult_target="backvoice",
            timeout_seconds=30,
            reasoning_effort="high",
        )
        locked_reply = locked["reply"]
        assert_true(not bool(locked_reply.get("available")), "singleton lock should block a duplicate drain")
        assert_true(
            "backvoice drain lock already held by pid" in str(locked_reply.get("reason") or ""),
            "locked drain should explain the singleton lock",
        )
        lock_path.unlink()

        floored = me_anna_ctl.dispatch_backvoice_request_once(
            workspace,
            prompt="What are we to each other?",
            advisory_prompt="bounded advisory prompt",
            source="backvoice_drain_selftest.floor",
            session_key="selftest-session",
            turn_id="turn-3",
            turn_mode="interactive_plan",
            authority_class="safe_prepare",
            consult_class="wake_review",
            consult_target="backvoice",
            timeout_seconds=30,
            reasoning_effort="high",
        )
        assert_true(str(floored["reply"].get("thinkingLevel")) == "xhigh", "major-organ backvoice drain should enforce an xhigh floor")
    finally:
        backvoice_worker.dispatch_request = original_dispatch
        try:
            (workspace / me_anna_ctl.BACKVOICE_DRAIN_LOCK_REL).unlink()
        except FileNotFoundError:
            pass

    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
