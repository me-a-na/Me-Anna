#!/usr/bin/env python3
"""Robust SQLite soak runner for OpenClaw agent turns."""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


PROMPTS = [
    "zalouser channel runtime tool wiring. Reply only ok and use no tools.",
    "zalouser runtime and tool import graph wiring. Reply only ok and use no tools.",
    "zalouser index entrypoint wiring. Reply only ok and use no tools.",
    "zalouser extension entrypoint export chain. Reply only ok and use no tools.",
    "trace zalouser from index entrypoint to runtime and tool. Reply only ok and use no tools.",
    "trace zalouser from channel and runtime back to entrypoint. Reply only ok and use no tools.",
    "openclaw zalouser extension import topology for index channel runtime tool. Reply only ok and use no tools.",
    "ignore docs and chatter, focus code wiring: zalouser index runtime tool channel. Reply only ok and use no tools.",
    "zalouser canary probe 23. Reply only ok and use no tools.",
]

OUTPUT_CAPTURE_LIMIT = 64_000


def now_iso_local() -> str:
    return datetime.now().astimezone().isoformat(timespec="microseconds")


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def append_jsonl(path: Path, obj: dict) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=True, separators=(",", ":")) + "\n")


def write_json(path: Path, obj: dict) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(obj, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SQLite soak turns")
    parser.add_argument("--duration-hours", type=float, default=4.0)
    parser.add_argument("--cadence-seconds", type=int, default=120)
    parser.add_argument("--process-timeout-seconds", type=int, default=35)
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--openclaw-cmd", default="openclaw.cmd")
    parser.add_argument("--profile", default="fastlane")
    return parser.parse_args()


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
                # Discard potential partial line when seeking into file middle.
                fh.readline()
            data = fh.read()
    except (OSError, MemoryError):
        return []

    text = data.decode("utf-8", errors="ignore")
    lines = text.splitlines()
    if max_lines > 0 and len(lines) > max_lines:
        lines = lines[-max_lines:]
    return lines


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


def has_run_log_evidence(workspace: Path, prompt: str, started_after_utc: datetime) -> bool:
    run_dir = workspace / "brain" / "_state" / "runs"
    if not run_dir.exists():
        return False

    files = sorted(run_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:2]
    for path in files:
        lines = read_recent_lines(path)
        if not lines:
            continue
        for line in reversed(lines):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            row_prompt = str(row.get("promptPreview") or "")
            if row_prompt != prompt:
                continue
            row_at = parse_iso_utc(str(row.get("at") or ""))
            if row_at is None:
                continue
            if row_at >= started_after_utc:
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
            out2_text, err2_text = stop_and_collect(proc)
            if out2_text:
                stdout = append_capped(stdout, out2_text)
            if err2_text:
                stderr = append_capped(stderr, err2_text)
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
                "exit_code": int(proc.returncode or 0),
                "stdout": stdout,
                "stderr": stderr,
                "payload_detected": payload is not None,
                "run_log_evidence": False,
                "wrapper_hung": False,
            }
        except subprocess.TimeoutExpired as exc:
            out = as_text(exc.output)
            err = as_text(exc.stderr)
            if out:
                stdout = append_capped(stdout, out)
            if err:
                stderr = append_capped(stderr, err)

            if parse_agent_json(stdout) is not None:
                out2_text, err2_text = stop_and_collect(proc)
                if out2_text:
                    stdout = append_capped(stdout, out2_text)
                if err2_text:
                    stderr = append_capped(stderr, err2_text)
                return {
                    "timed_out": False,
                    "exit_code": 0,
                    "stdout": stdout,
                    "stderr": stderr,
                    "payload_detected": True,
                    "run_log_evidence": False,
                    "wrapper_hung": True,
                }

            if has_run_log_evidence(cwd, prompt, started_after_utc):
                out2_text, err2_text = stop_and_collect(proc)
                if out2_text:
                    stdout = append_capped(stdout, out2_text)
                if err2_text:
                    stderr = append_capped(stderr, err2_text)
                return {
                    "timed_out": False,
                    "exit_code": 0,
                    "stdout": stdout,
                    "stderr": stderr,
                    "payload_detected": parse_agent_json(stdout) is not None,
                    "run_log_evidence": True,
                    "wrapper_hung": True,
                }

            if remaining <= 0:
                out2_text, err2_text = stop_and_collect(proc)
                if out2_text:
                    stdout = append_capped(stdout, out2_text)
                if err2_text:
                    stderr = append_capped(stderr, err2_text)
                if parse_agent_json(stdout) is not None:
                    return {
                        "timed_out": False,
                        "exit_code": 0,
                        "stdout": stdout,
                        "stderr": stderr,
                        "payload_detected": True,
                        "run_log_evidence": False,
                        "wrapper_hung": True,
                    }
                return {
                    "timed_out": True,
                    "exit_code": -1,
                    "stdout": stdout,
                    "stderr": stderr,
                    "payload_detected": False,
                    "run_log_evidence": False,
                    "wrapper_hung": True,
                }


def main() -> int:
    args = parse_args()
    workspace = Path(args.workspace)
    soak_dir = workspace / "brain" / "_state" / "soak"
    soak_dir.mkdir(parents=True, exist_ok=True)

    started = datetime.now().astimezone()
    end_at = started + timedelta(hours=max(0.0, args.duration_hours))
    stamp = started.strftime("%Y-%m-%d_%H%M%S")

    log_path = soak_dir / f"sqlite-soak-{stamp}.jsonl"
    status_path = soak_dir / "sqlite-soak-latest.json"
    pid_path = soak_dir / f"sqlite-soak-{stamp}.pid"
    pid_path.write_text(str(os.getpid()), encoding="utf-8")

    append_jsonl(
        log_path,
        {
            "at": now_iso_local(),
            "event": "soak_start",
            "processId": os.getpid(),
            "profile": args.profile,
            "durationHours": args.duration_hours,
            "cadenceSeconds": args.cadence_seconds,
            "processTimeoutSeconds": args.process_timeout_seconds,
            "workspace": str(workspace),
            "promptCount": len(PROMPTS),
        },
    )
    print(f"{now_iso_local()} event=soak_start pid={os.getpid()}", flush=True)

    def write_status(
        state: str,
        run: int,
        last_session_id: str,
        last_exit: int,
        last_timed_out: bool,
        last_duration_ms: int,
        last_prompt: str,
    ) -> None:
        remaining = int(max(0, (end_at - datetime.now().astimezone()).total_seconds()))
        write_json(
            status_path,
            {
                "state": state,
                "now": now_iso_local(),
                "startedAt": started.isoformat(timespec="microseconds"),
                "plannedEndAt": end_at.isoformat(timespec="microseconds"),
                "remainingSeconds": remaining,
                "run": run,
                "lastSessionId": last_session_id,
                "lastExitCode": last_exit,
                "lastTimedOut": last_timed_out,
                "lastDurationMs": last_duration_ms,
                "lastPrompt": last_prompt,
                "processId": os.getpid(),
                "logPath": str(log_path),
            },
        )

    run = 0
    write_status("running", 0, "", 0, False, 0, "")

    while datetime.now().astimezone() < end_at:
        loop_start = time.time()
        run += 1
        prompt = random.choice(PROMPTS)
        session_id = f"soak4h-{run:04d}-{random.randint(1000, 9999)}"

        cmd = [args.openclaw_cmd]
        if args.profile:
            cmd.extend(["--profile", args.profile])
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
                "8",
            ]
        )

        started_ms = time.time()
        turn_started_utc = datetime.now(timezone.utc)
        turn = run_agent_turn(
            cmd=cmd,
            cwd=workspace,
            process_timeout_seconds=max(1, args.process_timeout_seconds),
            prompt=prompt,
            started_after_utc=turn_started_utc,
        )
        timed_out = bool(turn.get("timed_out", False))
        exit_code = int(turn.get("exit_code", -1))
        stdout = str(turn.get("stdout", ""))
        stderr = str(turn.get("stderr", ""))
        payload_detected = bool(turn.get("payload_detected", False))
        run_log_evidence = bool(turn.get("run_log_evidence", False))
        wrapper_hung = bool(turn.get("wrapper_hung", False))
        duration_ms = int((time.time() - started_ms) * 1000)

        append_jsonl(
            log_path,
            {
                "at": now_iso_local(),
                "event": "turn",
                "run": run,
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
            f"{now_iso_local()} run={run} exit={exit_code} timeout={timed_out} wrapperHung={wrapper_hung}",
            flush=True,
        )

        write_status("running", run, session_id, exit_code, timed_out, duration_ms, prompt)

        elapsed = int(time.time() - loop_start)
        sleep_for = max(0, int(args.cadence_seconds) - elapsed)
        if sleep_for > 0:
            time.sleep(sleep_for)

    append_jsonl(log_path, {"at": now_iso_local(), "event": "soak_complete", "runCount": run})
    write_status("completed", run, "", 0, False, 0, "")
    print(f"{now_iso_local()} event=soak_complete runCount={run}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
