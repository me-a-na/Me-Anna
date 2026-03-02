#!/usr/bin/env python3
"""Deterministic selftest harness for headvoice_mailbox_tick.

This is intentionally lightweight and does not depend on the rest of the repo.
It builds a fake workspace layout and a fake main session transcript, then runs
headvoice_mailbox_tick.py as a subprocess and asserts behavior.

Covers:
- unsolicited packet emission + cooldown
- query/reply path
- debate token budget enforcement
- auto main-consumption loader snapshot
- M2: preflight token issuance + consume helper
- M2: interrupt pause + resume note
- schema failure diagnostics + dedupe
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str = ""


def make_fake_main_session(workspace: Path, state_root: Path, session_key: str) -> Path:
    sessions_dir = state_root / "agents" / "main" / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)

    session_id = "sess_" + os.urandom(4).hex()
    sessions_json = sessions_dir / "sessions.json"
    write_json(sessions_json, {session_key: {"sessionId": session_id}})

    session_file = sessions_dir / f"{session_id}.jsonl"
    # A single user message is enough to drive idleMinutes.
    append_jsonl(
        session_file,
        {
            "id": "msg_user_1",
            "type": "message",
            "timestamp": to_iso(now_utc() - timedelta(minutes=61)),
            "message": {
                "role": "user",
                "content": [{"type": "text", "text": "hello"}],
            },
        },
    )

    return session_file


def run_tick(
    script: Path,
    workspace: Path,
    state_root: Path,
    *,
    idle_minutes: int = 60,
    cooldown_minutes: int = 60,
    default_roundtrip_budget: int = 2,
    token_budget_max: int = 6,
    main_prompt_loader_path: str = "",
) -> dict[str, Any]:
    # Note: idleMinutes is computed from fake transcript; the CLI idle-minutes is the threshold.
    cmd = [
        "python",
        "-X",
        "utf8",
        str(script),
        "--workspace",
        str(workspace),
        "--profile",
        "fastlane",
        "--state-root",
        str(state_root),
        "--main-session-key",
        "agent:main:main",
        "--idle-minutes",
        str(idle_minutes),
        "--cooldown-minutes",
        str(cooldown_minutes),
        "--default-roundtrip-budget",
        str(default_roundtrip_budget),
        "--token-budget-max",
        str(token_budget_max),
    ]
    if main_prompt_loader_path:
        cmd.extend(["--main-prompt-loader-path", main_prompt_loader_path])

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
    stdout = proc.stdout.strip().splitlines()
    if not stdout:
        raise RuntimeError(f"tick produced no stdout; stderr={proc.stderr}")
    try:
        payload = json.loads(stdout[-1])
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"tick did not emit valid json: {stdout[-1]}") from exc

    if not isinstance(payload, dict):
        raise RuntimeError(f"tick payload not dict: {payload}")

    return payload


def assert_mode(payload: dict[str, Any], mode: str, reason: str) -> tuple[bool, str]:
    got_mode = str(payload.get("mode") or "")
    got_reason = str(payload.get("reason") or "")
    ok = got_mode == mode and got_reason == reason
    return ok, f"mode={got_mode} reason={got_reason}"


def enqueue_query(inbox_path: Path, *, question: str, max_remaining: int) -> str:
    query_id = "hq_" + os.urandom(4).hex()
    append_jsonl(
        inbox_path,
        {
            "kind": "headvoice_query_v1",
            "id": query_id,
            "created_at": to_iso(now_utc()),
            "question": question,
            "max_roundtrip_remaining": max_remaining,
        },
    )
    return query_id


def enqueue_preflight(inbox_path: Path, *, summary: str, tags: list[str]) -> str:
    req_id = "hp_" + os.urandom(4).hex()
    append_jsonl(
        inbox_path,
        {
            "kind": "headvoice_preflight_v1",
            "id": req_id,
            "created_at": to_iso(now_utc()),
            "action_tags": tags,
            "summary": summary,
            "urgency": "normal",
            "ttl_seconds": 600,
            "max_uses": 1,
            "task_id": "task_preflight_test",
        },
    )
    return req_id


def enqueue_interrupt(inbox_path: Path, *, urgent_task_id: str, interrupt_kind: str = "pause") -> str:
    req_id = "hi_" + os.urandom(4).hex()
    append_jsonl(
        inbox_path,
        {
            "kind": "headvoice_interrupt_v1",
            "id": req_id,
            "created_at": to_iso(now_utc()),
            "urgent_task_id": urgent_task_id,
            "resume_after_task_id": urgent_task_id,
            "interrupt_kind": interrupt_kind,
            "reason": "selftest interrupt",
        },
    )
    return req_id


def enqueue_task_complete(inbox_path: Path, *, task_id: str) -> str:
    req_id = "htc_" + os.urandom(4).hex()
    append_jsonl(
        inbox_path,
        {
            "kind": "headvoice_task_complete_v1",
            "id": req_id,
            "created_at": to_iso(now_utc()),
            "task_id": task_id,
            "status": "done",
        },
    )
    return req_id


def run_preflight_consume(workspace: Path, token: str) -> dict[str, Any]:
    script = workspace / "brain" / "tools" / "headvoice_preflight_consume.py"
    cmd = [
        "python",
        "-X",
        "utf8",
        str(script),
        "--workspace",
        str(workspace),
        "--token",
        token,
        "--require-tags",
        "brain_body_access",
        "--consume",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    stdout = proc.stdout.strip().splitlines()
    if not stdout:
        raise RuntimeError(f"consume produced no stdout; stderr={proc.stderr}")
    payload = json.loads(stdout[-1])
    if not isinstance(payload, dict):
        raise RuntimeError(f"consume payload not dict: {payload}")
    return payload


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="headvoice mailbox selftest")
    p.add_argument("--workspace", default="")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    results: list[TestResult] = []

    with tempfile.TemporaryDirectory(prefix="headvoice-selftest-") as tmp:
        workspace = Path(args.workspace).resolve() if args.workspace else Path(tmp) / "workspace"
        state_root = Path(tmp) / "state-root"
        workspace.mkdir(parents=True, exist_ok=True)

        # Copy the scripts into the fake workspace layout.
        tools_src = Path(__file__).resolve().parent
        tools_dst = workspace / "brain" / "tools"
        tools_dst.mkdir(parents=True, exist_ok=True)
        for name in (
            "headvoice_mailbox_tick.py",
            "headvoice_query_append.py",
            "headvoice_mailbox_selftest.py",
            "headvoice_preflight_consume.py",
        ):
            (tools_dst / name).write_text((tools_src / name).read_text(encoding="utf-8-sig"), encoding="utf-8")

        script = tools_dst / "headvoice_mailbox_tick.py"

        # Fake mailbox layout.
        headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
        headvoice_dir.mkdir(parents=True, exist_ok=True)
        outbox_path = headvoice_dir / "outbox.jsonl"
        inbox_path = headvoice_dir / "inbox.jsonl"
        latest_path = headvoice_dir / "latest.json"
        runlog_path = headvoice_dir / "runlog.jsonl"

        # Fake main session.
        make_fake_main_session(workspace, state_root, "agent:main:main")

        # 1) emit unsolicited when idle
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
        latest = read_json(latest_path)
        ok, detail = assert_mode(payload, "unsolicited", "idle_triggered_packet")
        ok = ok and str(latest.get("kind") or "") == "headvoice_packet_v1"
        results.append(TestResult("unsolicited_packet", ok, detail))

        # 2) cooldown prevents spam
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
        ok, detail = assert_mode(payload, "noop", "cooldown_active")
        results.append(TestResult("cooldown_prevents_packet", ok, detail))

        # 3) pending query -> reply
        query_id = enqueue_query(inbox_path, question="What should we do next?", max_remaining=2)
        payload = run_tick(script, workspace, state_root)
        latest = read_json(latest_path)
        ok, detail = assert_mode(payload, "reply", "answered_pending_query")
        ok = ok and str(latest.get("kind") or "") == "headvoice_reply_v1"
        ok = ok and (str(payload.get("pendingQueryId") or "") == query_id or str(payload.get("pendingInboxId") or "") == query_id)
        results.append(TestResult("pending_query_reply", ok, detail))

        # 4) token required when requesting depth beyond default (no token)
        query_id = enqueue_query(inbox_path, question="Deep debate without token.", max_remaining=5)
        payload = run_tick(script, workspace, state_root, default_roundtrip_budget=2)
        latest = read_json(latest_path)
        recommendation = str(latest.get("recommendation") or "")
        needs_token = "valid debate token" in recommendation.lower()
        ok, detail = assert_mode(payload, "reply", "answered_pending_query")
        ok = ok and (str(payload.get("pendingQueryId") or "") == query_id or str(payload.get("pendingInboxId") or "") == query_id) and needs_token
        results.append(TestResult("token_required_without_token", ok, detail + f"; recommendation={recommendation}"))

        # 5) valid token allows deep reply and decrements budget
        token_path = headvoice_dir / "debate_token.json"
        write_json(
            token_path,
            {
                "kind": "headvoice_debate_token_v1",
                "enabled": True,
                "expires_at": to_iso(now_utc() + timedelta(hours=1)),
                "budget_remaining": 2,
                "issued_by": "selftest",
            },
        )
        query_id = enqueue_query(inbox_path, question="Deep debate with token.", max_remaining=5)
        payload = run_tick(script, workspace, state_root, default_roundtrip_budget=2)
        latest = read_json(latest_path)
        recommendation = str(latest.get("recommendation") or "")
        token_after = read_json(token_path)
        remaining = int(token_after.get("budget_remaining") or 0)
        ok, detail = assert_mode(payload, "reply", "answered_pending_query")
        ok = ok and remaining == 1 and "valid debate token" not in recommendation.lower()
        results.append(TestResult("token_allows_and_decrements", ok, detail + f"; remaining={remaining}"))

        # 6) optional automatic main-consumption hook writes loader snapshot once and dedupes
        loader_path = headvoice_dir / "main_prompt_loader_test.md"
        consumed_path = headvoice_dir / "consumed.json"
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=0,
            cooldown_minutes=0,
            main_prompt_loader_path=str(loader_path),
        )
        auto = payload.get("autoMainConsumption") if isinstance(payload.get("autoMainConsumption"), dict) else {}
        consumed_state = read_json(consumed_path)
        consumed_id = str(consumed_state.get("last_consumed_id") or "")
        ok = str(auto.get("status") or "") == "consumed" and loader_path.exists() and bool(consumed_id)
        results.append(TestResult("auto_main_consumption_first_write", ok, f"status={auto.get('status')} consumedId={consumed_id}"))

        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=0,
            cooldown_minutes=0,
            main_prompt_loader_path=str(loader_path),
        )
        auto = payload.get("autoMainConsumption") if isinstance(payload.get("autoMainConsumption"), dict) else {}
        ok = str(auto.get("status") or "") == "noop" and str(auto.get("reason") or "") == "already_consumed"
        results.append(TestResult("auto_main_consumption_dedupe", ok, f"status={auto.get('status')} reason={auto.get('reason')}"))

        # 7) M2 preflight issuance writes token file + emits preflight response
        req_id = enqueue_preflight(inbox_path, summary="Read brain state", tags=["brain_body_access"])
        payload = run_tick(script, workspace, state_root)
        latest = read_json(latest_path)
        preflight_path = headvoice_dir / "preflight_tokens.json"
        tokens_state = read_json(preflight_path)
        token_list = tokens_state.get("tokens") if isinstance(tokens_state.get("tokens"), list) else []
        issued_token = str(latest.get("permit_token") or "")
        ok, detail = assert_mode(payload, "preflight", "preflight_issued")
        ok = ok and str(latest.get("kind") or "") == "headvoice_preflight_v1" and str(latest.get("reply_to") or "") == req_id
        ok = ok and bool(issued_token) and any(str(t.get("token") or "") == issued_token for t in token_list if isinstance(t, dict))
        results.append(TestResult("m2_preflight_issued", ok, detail + f"; token={issued_token}"))

        # 8) M2 consume helper validates + consumes token
        consume_payload = run_preflight_consume(workspace, issued_token)
        ok = str(consume_payload.get("status") or "") == "PASS" and "consumed" in str(consume_payload.get("reason") or "")
        results.append(TestResult("m2_preflight_consume", ok, f"reason={consume_payload.get('reason')} remaining={consume_payload.get('remainingUses')}"))

        # 9) M2 interrupt pauses thinking thread (snapshot + resume queue)
        urgent_task_id = "task_now_" + os.urandom(3).hex()
        interrupt_id = enqueue_interrupt(inbox_path, urgent_task_id=urgent_task_id)
        payload = run_tick(script, workspace, state_root)
        latest = read_json(latest_path)
        thinking_state = read_json(headvoice_dir / "thinking_state.json")
        suspended_rows = read_jsonl(headvoice_dir / "suspended_threads.jsonl")
        resume_rows = read_jsonl(headvoice_dir / "resume_queue.jsonl")
        ok, detail = assert_mode(payload, "interrupt", "suspended_active_thread")
        ok = ok and str(latest.get("kind") or "") == "headvoice_interrupt_v1" and str(latest.get("reply_to") or "") == interrupt_id
        ok = ok and str(thinking_state.get("status") or "") in {"paused", "cancelled"}
        ok = ok and any(str(r.get("resume_after_task_id") or "") == urgent_task_id for r in resume_rows if isinstance(r, dict))
        ok = ok and any(str(r.get("interrupt_id") or "") == interrupt_id for r in suspended_rows if isinstance(r, dict))
        results.append(TestResult("m2_interrupt_pause", ok, detail))

        # 10) M2 task complete emits resume note
        enqueue_task_complete(inbox_path, task_id=urgent_task_id)
        payload = run_tick(script, workspace, state_root)
        latest = read_json(latest_path)
        ok, detail = assert_mode(payload, "resume_note", "resume_note_emitted")
        ok = ok and str(latest.get("kind") or "") == "headvoice_resume_note_v1" and str(latest.get("resume_after_task_id") or "") == urgent_task_id
        results.append(TestResult("m2_resume_note", ok, detail))

        # 11) malformed inbox row triggers bounded diagnostic failure
        append_jsonl(
            inbox_path,
            {
                "kind": "headvoice_query_v1",
                "id": "hq_bad_schema",
                "created_at": to_iso(now_utc()),
                "max_roundtrip_remaining": 2,
            },
        )
        outbox_before = len(read_jsonl(outbox_path))
        payload = run_tick(script, workspace, state_root)
        outbox_after = read_jsonl(outbox_path)
        latest = read_json(latest_path)
        runlog_rows = read_jsonl(runlog_path)
        schema_issue = payload.get("schemaIssue") if isinstance(payload.get("schemaIssue"), dict) else {}
        runlog_schema_issue = {}
        if runlog_rows:
            last_run = runlog_rows[-1]
            if isinstance(last_run.get("schemaIssue"), dict):
                runlog_schema_issue = dict(last_run.get("schemaIssue"))

        ok = (
            str(payload.get("status") or "").upper() == "FAIL"
            and str(payload.get("mode") or "") == "diagnostic"
            and str(payload.get("reason") or "").startswith("schema_validation_failed")
            and str(latest.get("kind") or "") == "headvoice_diagnostic_v1"
            and len(outbox_after) == outbox_before + 1
            and str(schema_issue.get("code") or "") != ""
            and str(runlog_schema_issue.get("code") or "") != ""
        )
        detail = (
            f"status={payload.get('status')} mode={payload.get('mode')} reason={payload.get('reason')} "
            f"outboxDelta={len(outbox_after) - outbox_before} schemaCode={schema_issue.get('code')}"
        )
        results.append(TestResult("schema_failure_emits_diagnostic", ok, detail))

        # 12) same malformed inbox row is deduped (no diagnostic flood)
        outbox_count = len(outbox_after)
        payload = run_tick(script, workspace, state_root)
        outbox_after_dedupe = read_jsonl(outbox_path)
        ok = (
            str(payload.get("status") or "").upper() == "FAIL"
            and str(payload.get("mode") or "") == "diagnostic"
            and len(outbox_after_dedupe) == outbox_count
        )
        detail = (
            f"status={payload.get('status')} mode={payload.get('mode')} "
            f"reason={payload.get('reason')} outboxCount={len(outbox_after_dedupe)}"
        )
        results.append(TestResult("schema_failure_deduped", ok, detail))

    passed = sum(1 for item in results if item.ok)
    total = len(results)
    status = "PASS" if passed == total else "FAIL"

    output = {
        "status": status,
        "passed": passed,
        "total": total,
        "tests": [{"name": item.name, "ok": item.ok, "detail": item.detail} for item in results],
    }
    print(json.dumps(output, ensure_ascii=True, indent=2))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
