#!/usr/bin/env python3
"""Deterministic self-test suite for headvoice mailbox tick."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import uuid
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


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except Exception:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def run_tick(
    script: Path,
    workspace: Path,
    state_root: Path,
    *,
    idle_minutes: int,
    cooldown_minutes: int,
    default_roundtrip_budget: int = 2,
    token_budget_max: int = 6,
    main_prompt_loader_path: str = "",
) -> dict[str, Any]:
    context = {
        "profile": "monitor",
        "signals": [],
        "metrics": {
            "fallbackRate": 0.0,
            "mismatchRate": 0.0,
            "latencyP95Ms": 0.0,
        },
    }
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
        "--idle-minutes",
        str(max(0, idle_minutes)),
        "--cooldown-minutes",
        str(max(0, cooldown_minutes)),
        "--default-roundtrip-budget",
        str(max(1, default_roundtrip_budget)),
        "--token-budget-max",
        str(max(1, token_budget_max)),
        "--context-json",
        json.dumps(context, ensure_ascii=True),
    ]
    if str(main_prompt_loader_path or "").strip():
        cmd.extend(["--main-prompt-loader-path", str(main_prompt_loader_path)])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"tick failed rc={proc.returncode}: {(proc.stderr or proc.stdout).strip()}")

    payload: dict[str, Any] = {}
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        candidate = json.loads(line)
        if isinstance(candidate, dict):
            payload = candidate
    if not payload:
        raise RuntimeError(f"tick returned no json payload: {proc.stdout!r}")
    return payload


def make_fake_main_session(state_root: Path, *, session_key: str, user_text: str, user_at: datetime) -> None:
    sessions_dir = state_root / "agents" / "main" / "sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)

    session_id = "11111111-2222-3333-4444-555555555555"
    sessions_index = {session_key: {"sessionId": session_id, "label": "main"}}
    write_json(sessions_dir / "sessions.json", sessions_index)

    row = {
        "id": "m_user_1",
        "type": "message",
        "timestamp": to_iso(user_at),
        "message": {
            "role": "user",
            "content": [{"type": "text", "text": user_text}],
        },
    }
    write_jsonl(sessions_dir / f"{session_id}.jsonl", [row])


def enqueue_query(inbox_path: Path, *, question: str, max_remaining: int) -> str:
    query_id = "hq_" + uuid.uuid4().hex[:10]
    row = {
        "kind": "headvoice_query_v1",
        "id": query_id,
        "created_at": to_iso(now_utc()),
        "question": question,
        "max_roundtrip_remaining": max_remaining,
    }
    append_jsonl(inbox_path, row)
    return query_id


def assert_mode(payload: dict[str, Any], expected_mode: str, expected_reason: str | None = None) -> tuple[bool, str]:
    mode = str(payload.get("mode") or "")
    reason = str(payload.get("reason") or "")
    if mode != expected_mode:
        return False, f"mode={mode} expected={expected_mode} reason={reason}"
    if expected_reason is not None and reason != expected_reason:
        return False, f"reason={reason} expected={expected_reason}"
    return True, f"mode={mode} reason={reason}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Headvoice mailbox deterministic selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    args = parser.parse_args()

    script = Path(args.workspace) / "brain" / "tools" / "headvoice_mailbox_tick.py"
    if not script.exists():
        print(json.dumps({"status": "FAIL", "error": f"missing script: {script}"}, ensure_ascii=True))
        return 2

    results: list[TestResult] = []

    with tempfile.TemporaryDirectory(prefix="headvoice-selftest-") as temp_dir:
        root = Path(temp_dir)
        workspace = root / "workspace"
        state_root = root / "state" / ".openclaw-fastlane"

        headvoice_dir = workspace / "brain" / "_state" / "body" / "headvoice"
        headvoice_dir.mkdir(parents=True, exist_ok=True)
        inbox_path = headvoice_dir / "inbox.jsonl"
        outbox_path = headvoice_dir / "outbox.jsonl"
        latest_path = headvoice_dir / "latest.json"
        runlog_path = headvoice_dir / "runlog.jsonl"

        make_fake_main_session(
            state_root,
            session_key="agent:main:main",
            user_text="Accessed Memory (auto): synthetic noisy payload should be ignored",
            user_at=now_utc() - timedelta(minutes=120),
        )

        # 1) idle-trigger unsolicited packet
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
        ok, detail = assert_mode(payload, "unsolicited", "idle_triggered_packet")
        latest = read_json(workspace / "brain" / "_state" / "body" / "headvoice" / "latest.json")
        monologue = list(latest.get("internal_monologue") or []) if isinstance(latest, dict) else []
        ignored_anchor_ok = not any(
            isinstance(item, dict) and str(item.get("q") or "").startswith("What user context")
            for item in monologue
        )
        ok = ok and ignored_anchor_ok and str(latest.get("kind") or "") == "headvoice_packet_v1"
        detail += "; noisy-user-preview-filter=" + ("PASS" if ignored_anchor_ok else "FAIL")
        results.append(TestResult("idle_unsolicited_packet", ok, detail))

        # 2) cooldown suppression
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
        ok, detail = assert_mode(payload, "noop", "cooldown_active")
        results.append(TestResult("cooldown_suppression", ok, detail))

        # 3) pending query reply path (bypasses idle/cooldown)
        query_id = enqueue_query(inbox_path, question="Challenge proposal A.", max_remaining=2)
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
        ok, detail = assert_mode(payload, "reply", "answered_pending_query")
        ok = ok and str(payload.get("pendingQueryId") or "") == query_id
        results.append(TestResult("pending_query_reply", ok, detail + f"; query={query_id}"))

        # 4) token required path when requested depth exceeds default budget
        query_id = enqueue_query(inbox_path, question="Deep debate without token.", max_remaining=5)
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
            default_roundtrip_budget=2,
            token_budget_max=6,
        )
        latest = read_json(workspace / "brain" / "_state" / "body" / "headvoice" / "latest.json")
        recommendation = str(latest.get("recommendation") or "")
        needs_token = "valid debate token" in recommendation.lower()
        ok, detail = assert_mode(payload, "reply", "answered_pending_query")
        ok = ok and str(payload.get("pendingQueryId") or "") == query_id and needs_token
        results.append(TestResult("token_required_without_token", ok, detail + f"; recommendation={recommendation}"))

        # 5) valid token allows deep reply and decrements budget
        token_path = workspace / "brain" / "_state" / "body" / "headvoice" / "debate_token.json"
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
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
            default_roundtrip_budget=2,
            token_budget_max=6,
        )
        latest = read_json(workspace / "brain" / "_state" / "body" / "headvoice" / "latest.json")
        recommendation = str(latest.get("recommendation") or "")
        token_after = read_json(token_path)
        remaining = int(token_after.get("budget_remaining") or 0)
        ok, detail = assert_mode(payload, "reply", "answered_pending_query")
        ok = ok and str(payload.get("pendingQueryId") or "") == query_id and remaining == 1
        ok = ok and "valid debate token" not in recommendation.lower()
        detail += f"; remaining={remaining}; recommendation={recommendation}"
        results.append(TestResult("token_allows_and_decrements", ok, detail))

        # 6) optional automatic main-consumption hook writes loader snapshot once and dedupes
        loader_path = workspace / "brain" / "_state" / "body" / "headvoice" / "main_prompt_loader_test.md"
        consumed_path = workspace / "brain" / "_state" / "body" / "headvoice" / "consumed.json"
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
        detail = f"status={auto.get('status')} consumedId={auto.get('consumedId')} path={loader_path}"
        results.append(TestResult("auto_main_consumption_first_write", ok, detail))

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
        detail = f"status={auto.get('status')} reason={auto.get('reason')} consumedId={auto.get('consumedId')}"
        results.append(TestResult("auto_main_consumption_dedupe", ok, detail))

        # 7) malformed inbox row triggers bounded diagnostic failure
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
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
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

        # 8) same malformed inbox row is deduped (no diagnostic flood)
        outbox_count = len(outbox_after)
        payload = run_tick(
            script,
            workspace,
            state_root,
            idle_minutes=60,
            cooldown_minutes=60,
        )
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
