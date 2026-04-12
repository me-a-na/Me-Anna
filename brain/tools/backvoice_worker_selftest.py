#!/usr/bin/env python3
"""Self-tests for the backvoice worker file-queue and health model."""

from __future__ import annotations

import json
import pathlib
import tempfile
from typing import Any

import backvoice_worker


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def make_workspace() -> pathlib.Path:
    root = pathlib.Path(tempfile.mkdtemp(prefix="me_anna_backvoice_worker_"))
    (root / "brain" / "config").mkdir(parents=True, exist_ok=True)
    (root / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
    policy = backvoice_worker.default_policy()
    (root / backvoice_worker.POLICY_REL).write_text(json.dumps(policy, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return root


def fake_success_dispatch(_: pathlib.Path, request: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": backvoice_worker.WORKER_REPLY_KIND,
        "requestId": request["requestId"],
        "createdAt": backvoice_worker.now_iso(),
        "completedAt": backvoice_worker.now_iso(),
        "status": "PASS",
        "available": True,
        "workerHealthClass": "ready",
        "causeClass": "",
        "summary": "Backvoice worker returned a bounded advisory.",
        "reason": "ok",
        "nextAction": "continue",
        "confidence": 0.91,
        "latencyMs": 10,
        "retryAfterSeconds": 0,
        "providerRef": str(((policy.get("transport") or {}) if isinstance(policy.get("transport"), dict) else {}).get("providerRef") or "openai-codex"),
        "providerLabel": "codex",
        "authProfileRef": "fastlane-backvoice",
        "mainProfileRef": "fastlane",
        "backvoiceProfileRef": "fastlane-backvoice",
        "runtimeRoot": "C:\\Users\\Ceausexu\\.openclaw-fastlane-backvoice",
        "artifactPaths": [],
        "evidencePaths": [],
        "router": {},
        "headvoiceLatest": {},
    }


def fake_failure_dispatch(cause_class: str):
    def _dispatch(_: pathlib.Path, request: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
        health = cause_class if cause_class in backvoice_worker.HEALTH_CLASSES else "worker_down"
        return {
            "kind": backvoice_worker.WORKER_REPLY_KIND,
            "requestId": request["requestId"],
            "createdAt": backvoice_worker.now_iso(),
            "completedAt": backvoice_worker.now_iso(),
            "status": "FAIL",
            "available": False,
            "workerHealthClass": health,
            "causeClass": cause_class,
            "summary": f"failure: {cause_class}",
            "reason": f"failure: {cause_class}",
            "nextAction": "retry later",
            "confidence": 0.0,
            "latencyMs": 11,
            "retryAfterSeconds": 0,
            "providerRef": str(((policy.get("transport") or {}) if isinstance(policy.get("transport"), dict) else {}).get("providerRef") or "openai-codex"),
            "providerLabel": "codex",
            "authProfileRef": "fastlane-backvoice",
            "mainProfileRef": "fastlane",
            "backvoiceProfileRef": "fastlane-backvoice",
            "runtimeRoot": "C:\\Users\\Ceausexu\\.openclaw-fastlane-backvoice",
            "artifactPaths": [],
            "evidencePaths": [],
            "router": {},
            "headvoiceLatest": {},
        }

    return _dispatch


def main() -> int:
    workspace = make_workspace()
    policy = backvoice_worker.load_policy(workspace)

    request = backvoice_worker.submit_request(
        workspace,
        prompt="who are you to your self?",
        advisory_prompt="bounded advisory prompt",
        source="selftest",
        session_key="selftest-session",
        turn_id="turn-1",
        turn_mode="interactive_execute",
        authority_class="safe_read",
        consult_class="self_identity",
        consult_target="backvoice",
        timeout_seconds=30,
        attempt_index=0,
        policy=policy,
    )
    request_file = backvoice_worker.request_path(workspace, request["requestId"], policy)
    assert_true(request_file.exists(), "request file should be created")

    first_lock = backvoice_worker.create_request_lock(request_file)
    second_lock = backvoice_worker.create_request_lock(request_file)
    assert_true(first_lock is not None, "first request lock should succeed")
    assert_true(second_lock is None, "second request lock should fail for duplicate safety")
    backvoice_worker.release_request_lock(first_lock)

    success = backvoice_worker.process_pending_request_once(workspace, policy, dispatcher=fake_success_dispatch)
    assert_true(isinstance(success, dict) and bool(success.get("available")), "worker should process and write a successful reply")
    waited = backvoice_worker.wait_for_reply(workspace, request["requestId"], timeout_seconds=2, policy=policy)
    assert_true(isinstance(waited, dict) and bool(waited.get("available")), "wait_for_reply should return the reply file")
    archived_request_file = backvoice_worker.resolve_request_artifact_path(workspace, request["requestId"], policy)
    assert_true(archived_request_file.exists(), "completed request should remain available via resolved request artifact path")
    assert_true(archived_request_file.parent == backvoice_worker.terminal_request_dir(workspace, policy), "completed request should be retired into the terminal archive directory")
    assert_true(not request_file.exists(), "completed request should no longer remain in the active queue directory")
    terminal_files = list(backvoice_worker.terminal_request_dir(workspace, policy).glob("*.json"))
    assert_true(len(terminal_files) >= 1, "terminal archive directory should contain retired request artifacts")

    state = backvoice_worker.build_runtime_state(workspace, policy)
    assert_true(bool(state.get("workerReady")), "worker state should be ready after a successful request")

    for cause in ("desktop_absent", "provider_timeout", "auth_expired"):
        req = backvoice_worker.submit_request(
            workspace,
            prompt=f"failure case {cause}",
            advisory_prompt="failure advisory prompt",
            source="selftest",
            session_key="selftest-session",
            turn_id=f"turn-{cause}",
            turn_mode="interactive_execute",
            authority_class="safe_read",
            consult_class="operator_relationship",
            consult_target="backvoice",
            timeout_seconds=30,
            attempt_index=0,
            policy=policy,
        )
        failure = backvoice_worker.process_pending_request_once(workspace, policy, dispatcher=fake_failure_dispatch(cause))
        assert_true(coerce_text := str(failure.get("causeClass") or ""), f"failure reply should include cause class for {cause}")
        assert_true(coerce_text == cause, f"failure cause should remain {cause}")
        failed_state = backvoice_worker.load_state(workspace, policy)
        assert_true(str(failed_state.get("lastFailureCauseClass") or "") == cause, f"state should track last failure cause {cause}")

    stale_request = backvoice_worker.submit_request(
        workspace,
        prompt="stale case",
        advisory_prompt="stale advisory prompt",
        source="selftest",
        session_key="selftest-session",
        turn_id="turn-stale",
        turn_mode="interactive_execute",
        authority_class="safe_read",
        consult_class="meaning_reflection",
        consult_target="backvoice",
        timeout_seconds=30,
        attempt_index=0,
        policy=policy,
    )
    stale_path = backvoice_worker.request_path(workspace, stale_request["requestId"], policy)
    stale_payload = backvoice_worker.read_json(stale_path, {})
    stale_payload["status"] = "processing"
    stale_payload["startedAt"] = "2000-01-01T00:00:00Z"
    backvoice_worker.write_json(stale_path, stale_payload)
    stale_state = backvoice_worker.build_runtime_state(workspace, policy)
    assert_true(str(stale_state.get("workerHealthClass") or "") == "stale_reply", "stale processing request should mark worker as stale_reply")
    stale_payload["status"] = "completed"
    backvoice_worker.write_json(stale_path, stale_payload)

    down_state = backvoice_worker.write_state(
        workspace,
        {
            "workerPid": 999999,
            "workerRunning": False,
            "workerHealthClass": "ready",
            "lastHeartbeatAt": "2000-01-01T00:00:00Z",
            "summary": "",
        },
        policy,
    )
    built_down = backvoice_worker.build_runtime_state(workspace, policy)
    assert_true(str(built_down.get("workerHealthClass") or "") == "worker_down", "missing/stale worker should become worker_down")

    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
