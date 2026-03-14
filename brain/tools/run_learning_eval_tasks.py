#!/usr/bin/env python3
"""Run bounded real-task learning eval turns for policy-tuner rollout gates."""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OUTPUT_CAPTURE_LIMIT = 64_000


def now_iso_local() -> str:
    return datetime.now().astimezone().isoformat(timespec="microseconds")


def append_jsonl(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=True, separators=(",", ":")) + "\n")


def write_json(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def parse_agent_json(stdout_text: str) -> dict[str, Any] | None:
    text = stdout_text.strip()
    if not text:
        return None
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    candidate = text[start : end + 1]
    try:
        obj = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    if isinstance(obj, dict) and ("payloads" in obj or "meta" in obj):
        return obj
    return None


def parse_iso_utc(value: str) -> datetime | None:
    raw = (value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return ""


def append_capped(existing: str, extra: str, limit: int = OUTPUT_CAPTURE_LIMIT) -> str:
    if not extra:
        return existing
    if not existing:
        return extra[-limit:]
    combined = existing + extra
    if len(combined) <= limit:
        return combined
    return combined[-limit:]


def kill_process_tree(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=6,
            )
        except (OSError, subprocess.SubprocessError):
            pass
        return
    try:
        proc.terminate()
    except OSError:
        pass


def stop_and_collect(proc: subprocess.Popen[str]) -> tuple[str, str]:
    kill_process_tree(proc)
    try:
        out, err = proc.communicate(timeout=3)
        return as_text(out), as_text(err)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass
        try:
            out, err = proc.communicate(timeout=3)
            return as_text(out), as_text(err)
        except subprocess.TimeoutExpired:
            return "", ""


def read_recent_lines(path: Path, max_bytes: int = 512_000, max_lines: int = 4_000) -> list[str]:
    try:
        size = path.stat().st_size
    except OSError:
        return []
    start = max(0, size - max_bytes)
    try:
        with path.open("rb") as fh:
            if start > 0:
                fh.seek(start)
                fh.readline()
            data = fh.read()
    except (OSError, MemoryError):
        return []
    text = data.decode("utf-8", errors="ignore")
    lines = text.splitlines()
    if max_lines > 0 and len(lines) > max_lines:
        lines = lines[-max_lines:]
    return lines


def has_run_log_evidence(workspace: Path, prompt: str, started_after_utc: datetime) -> bool:
    run_dir = workspace / "brain" / "_state" / "runs"
    if not run_dir.exists():
        return False
    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:2]
    for path in files:
        for line in reversed(read_recent_lines(path)):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            if str(row.get("promptPreview") or "") != prompt:
                continue
            row_at = parse_iso_utc(str(row.get("at") or ""))
            if row_at and row_at >= started_after_utc:
                return True
    return False


def run_agent_turn(
    cmd: list[str],
    cwd: Path,
    process_timeout_seconds: int,
    prompt: str,
    started_after_utc: datetime,
) -> dict[str, Any]:
    creationflags = 0
    if os.name == "nt":
        creationflags = int(getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))

    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        creationflags=creationflags,
    )

    deadline = time.time() + max(1, process_timeout_seconds)
    stdout = ""
    stderr = ""

    while True:
        if has_run_log_evidence(cwd, prompt, started_after_utc):
            out_text, err_text = stop_and_collect(proc)
            if out_text:
                stdout = append_capped(stdout, out_text)
            if err_text:
                stderr = append_capped(stderr, err_text)
            return {
                "timed_out": False,
                "exit_code": 0,
                "stdout": stdout,
                "stderr": stderr,
                "payload_detected": parse_agent_json(stdout) is not None,
                "run_log_evidence": True,
                "wrapper_hung": True,
            }

        remaining = deadline - time.time()
        slice_timeout = max(0.1, min(0.5, remaining))
        try:
            out, err = proc.communicate(timeout=slice_timeout)
            out_text = as_text(out)
            err_text = as_text(err)
            if out_text:
                stdout = append_capped(stdout, out_text)
            if err_text:
                stderr = append_capped(stderr, err_text)
            payload = parse_agent_json(stdout)
            return {
                "timed_out": False,
                "exit_code": int(proc.returncode if proc.returncode is not None else -1),
                "stdout": stdout,
                "stderr": stderr,
                "payload_detected": payload is not None,
                "run_log_evidence": has_run_log_evidence(cwd, prompt, started_after_utc),
                "wrapper_hung": False,
            }
        except subprocess.TimeoutExpired as exc:
            out_text = as_text(getattr(exc, "output", ""))
            err_text = as_text(getattr(exc, "stderr", ""))
            if out_text:
                stdout = append_capped(stdout, out_text)
            if err_text:
                stderr = append_capped(stderr, err_text)

        if time.time() >= deadline:
            out_text, err_text = stop_and_collect(proc)
            if out_text:
                stdout = append_capped(stdout, out_text)
            if err_text:
                stderr = append_capped(stderr, err_text)
            evidence = has_run_log_evidence(cwd, prompt, started_after_utc)
            return {
                "timed_out": not evidence,
                "exit_code": 0 if evidence else -9,
                "stdout": stdout,
                "stderr": stderr,
                "payload_detected": parse_agent_json(stdout) is not None,
                "run_log_evidence": evidence,
                "wrapper_hung": bool(evidence),
            }


PROMPTS = [
    "Read TASKLIST.md and report how many unchecked items remain.",
    "List files under brain/tools that start with body_v1_.",
    "Check whether docs/ME_ANNA_DECLARATION_2026-02-25.md exists and reply yes/no.",
    "Read docs/BODY_V1_KICKOFF.md and list the bullet points under 'Not in v1'.",
    "Find where continuitySqliteReadCanaryPercent appears and reply with file paths only.",
    "Read brain/tools/policy_tuner_eval_suite.py and report the default --tail-modern value.",
    "Read brain/tools/policy_tuner_eval_suite.py and report the default --min-runs value.",
    "Report git status in one line for this workspace.",
    "Read brain/_state/reports/me-anna-closeout-declaration-2026-02-25_122727.json and return declarationReady.",
    "Find autoTuneCreditContractVersion in the extension code and return the line context.",
    "Read TASKLIST.md and report completed vs pending checkbox totals.",
    "Read docs/OPERATIONS_A_TO_Z.md and list the top section headers.",
    "Read brain/tools/sqlite_sovereignty_drill.py and report accepted --surface values.",
    "Read brain/tools/sqlite_integrity_check.py and report expected journal mode.",
    "Read docs/ME_ANNA_DECLARATION_2026-02-25.md and report declarationReady.",
    "Search for 'policy-tuner-journal.jsonl' references and return file paths.",
    "Read brain/tools/phase9_promotion_readiness.py and list the checks it runs.",
    "Read .openclaw/extensions/brain-autorecall/openclaw.plugin.json and report autoTuneCanaryPercent label text.",
    "Read README.md and report the first three headings.",
    "Read HEARTBEAT.md and summarize the top operational constraints in two bullets.",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run real-task learning rollout evaluation turns")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--openclaw-cmd", default="openclaw.cmd")
    parser.add_argument("--profile", default="fastlane")
    parser.add_argument("--turns", type=int, default=20)
    parser.add_argument("--process-timeout-seconds", type=int, default=50)
    parser.add_argument("--agent-timeout-seconds", type=int, default=12)
    parser.add_argument("--log-prefix", default="learning-eval")
    return parser.parse_args()


def as_int(value: Any, fallback: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return fallback


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    if not workspace.exists():
        print(
            '{"status":"ERROR","error":"workspace missing"}'
        )
        return 2

    turns = max(1, min(40, int(args.turns)))
    started_at = datetime.now().astimezone()
    stamp = started_at.strftime("%Y-%m-%d_%H%M%S")

    eval_dir = workspace / "brain" / "_state" / "evals"
    eval_dir.mkdir(parents=True, exist_ok=True)
    log_path = eval_dir / f"{args.log_prefix}-{stamp}.jsonl"
    latest_path = eval_dir / f"{args.log_prefix}-latest.json"

    timeout_count = 0
    nonzero_count = 0
    run = 0

    def write_status(state: str, last_session: str, last_exit: int, last_timeout: bool, last_prompt: str) -> None:
        write_json(
            latest_path,
            {
                "state": state,
                "startedAt": started_at.isoformat(),
                "updatedAt": datetime.now().astimezone().isoformat(),
                "run": run,
                "turnsPlanned": turns,
                "timeouts": timeout_count,
                "nonZeroExit": nonzero_count,
                "lastSessionId": last_session,
                "lastExitCode": last_exit,
                "lastTimedOut": bool(last_timeout),
                "lastPrompt": last_prompt,
                "logPath": str(log_path),
            },
        )

    write_status("running", "", 0, False, "")

    for idx in range(turns):
        run += 1
        prompt = PROMPTS[idx % len(PROMPTS)]
        prompt_id = f"p{(idx % len(PROMPTS)) + 1:02d}"
        session_id = f"learn-eval-{run:02d}-{random.randint(1000, 9999)}"

        cmd = [args.openclaw_cmd]
        if args.profile.strip():
            cmd.extend(["--profile", args.profile.strip()])
        cmd.extend(
            [
                "agent",
                "--local",
                "--session-id",
                session_id,
                "--message",
                prompt,
                "--json",
                "--timeout",
                str(max(4, int(args.agent_timeout_seconds))),
            ]
        )

        started_utc = datetime.now(timezone.utc)
        started_ms = time.time()
        turn = run_agent_turn(
            cmd=cmd,
            cwd=workspace,
            process_timeout_seconds=max(5, int(args.process_timeout_seconds)),
            prompt=prompt,
            started_after_utc=started_utc,
        )
        duration_ms = int((time.time() - started_ms) * 1000)
        timed_out = bool(turn.get("timed_out", False))
        exit_code = as_int(turn.get("exit_code"), -1)
        payload_detected = bool(turn.get("payload_detected", False))
        run_log_evidence = bool(turn.get("run_log_evidence", False))
        wrapper_hung = bool(turn.get("wrapper_hung", False))
        stdout = str(turn.get("stdout", ""))
        stderr = str(turn.get("stderr", ""))

        if timed_out:
            timeout_count += 1
        if exit_code != 0:
            nonzero_count += 1

        append_jsonl(
            log_path,
            {
                "at": now_iso_local(),
                "event": "turn",
                "run": run,
                "promptId": prompt_id,
                "sessionId": session_id,
                "prompt": prompt,
                "processTimedOut": timed_out,
                "exitCode": exit_code,
                "durationMs": duration_ms,
                "payloadDetected": payload_detected,
                "runLogEvidenceDetected": run_log_evidence,
                "wrapperHung": wrapper_hung,
                "stdoutChars": len(stdout),
                "stderrChars": len(stderr),
                "stdoutPreview": stdout[:180],
                "stderrPreview": stderr[:180],
            },
        )
        print(
            f"{now_iso_local()} run={run}/{turns} exit={exit_code} timeout={timed_out} promptId={prompt_id}",
            flush=True,
        )
        write_status("running", session_id, exit_code, timed_out, prompt)

    append_jsonl(
        log_path,
        {
            "at": now_iso_local(),
            "event": "suite_complete",
            "runCount": run,
            "timeouts": timeout_count,
            "nonZeroExit": nonzero_count,
        },
    )
    write_status("completed", "", 0, False, "")

    status = "PASS" if timeout_count == 0 and nonzero_count == 0 else "WARN"
    print(
        f'{{"status":"{status}","turns":{run},"timeouts":{timeout_count},"nonZeroExit":{nonzero_count},"logPath":"{str(log_path).replace("\\", "\\\\")}"}}'
    )
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
