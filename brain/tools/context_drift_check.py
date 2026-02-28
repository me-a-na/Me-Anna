#!/usr/bin/env python3
"""Auto-lite context drift checker for fastlane operations.

Design goals:
- deterministic, low-noise checks
- hard drift alerts only (missing anchors / sustained critical context pressure)
- soft pressure auto-handled via mode latch (no chat spam)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import statistics
import subprocess
from typing import Any


DEFAULT_REQUIRED_FILES = [
    "AGENTS.md",
    "SOUL.md",
    "IDENTITY.md",
    "USER.md",
    "TASKLIST.md",
    "docs/OPERATIONS_A_TO_Z.md",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check context drift and emit a low-noise status JSON")
    parser.add_argument(
        "--workspace",
        default=r"C:\OpenClaw Brain FastLane\workspace",
        help="Workspace root",
    )
    parser.add_argument(
        "--profile",
        default="fastlane",
        help="OpenClaw profile for status reads",
    )
    parser.add_argument(
        "--state-file",
        default=r"brain\_state\body\context-drift-state.json",
        help="State JSON path (relative to workspace unless absolute)",
    )
    parser.add_argument(
        "--runlog",
        default=r"brain\_state\body\context-drift-runlog.jsonl",
        help="Runlog JSONL path (relative to workspace unless absolute)",
    )
    parser.add_argument(
        "--high-watermark",
        type=float,
        default=75.0,
        help="Percent-used high watermark for entering pressure mode",
    )
    parser.add_argument(
        "--critical-watermark",
        type=float,
        default=92.0,
        help="Critical percent-used threshold (requires confirmation sample)",
    )
    parser.add_argument(
        "--recovery-watermark",
        type=float,
        default=60.0,
        help="Percent-used threshold for pressure-mode recovery",
    )
    parser.add_argument(
        "--spike-ratio",
        type=float,
        default=1.30,
        help="Current/baseline ratio that counts as pressure signal",
    )
    parser.add_argument(
        "--min-percent-for-spike",
        type=float,
        default=35.0,
        help="Ignore spike-ratio signals under this absolute percent",
    )
    parser.add_argument(
        "--recovery-checks",
        type=int,
        default=3,
        help="Consecutive clean checks required to exit pressure mode",
    )
    parser.add_argument(
        "--status-timeout-seconds",
        type=int,
        default=30,
        help="Timeout for `openclaw status --json`",
    )
    parser.add_argument(
        "--autofix-missing-required",
        action="store_true",
        help="Attempt safe git-based restore for missing/empty required anchor files",
    )
    parser.add_argument(
        "--autofix-max-files",
        type=int,
        default=8,
        help="Max required files to attempt restore for in one run",
    )
    return parser.parse_args()


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def resolve_path(workspace: pathlib.Path, value: str) -> pathlib.Path:
    path = pathlib.Path(value)
    if path.is_absolute():
        return path
    return workspace / path


def load_json(path: pathlib.Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: pathlib.Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=True) + "\n")


def extract_json_from_text(raw: str) -> dict[str, Any]:
    text = (raw or "").strip()
    if not text:
        raise RuntimeError("empty status output")
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise RuntimeError("status output did not contain JSON object")
    return json.loads(text[start : end + 1])


def run_status_json(profile: str, timeout_seconds: int) -> dict[str, Any]:
    cmd = ["openclaw.cmd", "--profile", profile, "status", "--json"]
    completed = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=max(5, timeout_seconds),
        check=False,
    )
    if completed.returncode != 0:
        stderr = (completed.stderr or "").strip()
        stdout = (completed.stdout or "").strip()
        detail = stderr or stdout or f"exit={completed.returncode}"
        raise RuntimeError(f"status command failed: {detail}")
    return extract_json_from_text(completed.stdout)


def pick_main_session(status_payload: dict[str, Any]) -> dict[str, Any] | None:
    sessions = status_payload.get("sessions") if isinstance(status_payload, dict) else None
    recent = sessions.get("recent") if isinstance(sessions, dict) else None
    if not isinstance(recent, list):
        return None

    exact = next((row for row in recent if isinstance(row, dict) and row.get("key") == "agent:main:main"), None)
    if exact:
        return exact
    fallback = next((row for row in recent if isinstance(row, dict) and row.get("agentId") == "main"), None)
    if fallback:
        return fallback
    return None


def parse_percent(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except Exception:
        return None


def check_required_files(workspace: pathlib.Path, required_files: list[str]) -> tuple[list[str], list[str]]:
    missing: list[str] = []
    empty: list[str] = []
    for rel in required_files:
        target = workspace / rel
        if not target.exists():
            missing.append(rel)
            continue
        try:
            if target.is_file() and target.stat().st_size <= 0:
                empty.append(rel)
        except OSError:
            empty.append(rel)
    return missing, empty


def run_git(workspace: pathlib.Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(workspace), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def is_git_workspace(workspace: pathlib.Path) -> bool:
    probe = run_git(workspace, ["rev-parse", "--is-inside-work-tree"])
    return probe.returncode == 0 and (probe.stdout or "").strip().lower() == "true"


def is_tracked_file(workspace: pathlib.Path, rel_path: str) -> bool:
    probe = run_git(workspace, ["ls-files", "--error-unmatch", "--", rel_path])
    return probe.returncode == 0


def restore_required_files_from_git(
    workspace: pathlib.Path,
    file_paths: list[str],
    max_files: int,
) -> dict[str, Any]:
    candidates = sorted({p for p in file_paths if p})
    if max_files > 0:
        candidates = candidates[:max_files]

    payload: dict[str, Any] = {
        "attempted": candidates,
        "restored": [],
        "skippedUntracked": [],
        "failed": [],
    }

    if not candidates:
        return payload

    if not is_git_workspace(workspace):
        payload["failed"].append("workspace_not_git_repo")
        return payload

    for rel in candidates:
        if not is_tracked_file(workspace, rel):
            payload["skippedUntracked"].append(rel)
            continue

        restore = run_git(workspace, ["restore", "--source=HEAD", "--", rel])
        if restore.returncode != 0:
            detail = (restore.stderr or restore.stdout or "git restore failed").strip()
            payload["failed"].append(f"{rel}:{detail}")
            continue

        target = workspace / rel
        if not target.exists():
            payload["failed"].append(f"{rel}:restore_completed_but_file_missing")
            continue

        try:
            if target.is_file() and target.stat().st_size <= 0:
                payload["failed"].append(f"{rel}:restored_file_empty")
                continue
        except OSError:
            payload["failed"].append(f"{rel}:stat_error_after_restore")
            continue

        payload["restored"].append(rel)

    return payload


def main() -> int:
    args = parse_args()
    now = utc_now_iso()
    workspace = pathlib.Path(args.workspace)

    state_path = resolve_path(workspace, args.state_file)
    runlog_path = resolve_path(workspace, args.runlog)

    default_state: dict[str, Any] = {
        "version": 1,
        "pressureMode": False,
        "cleanStreak": 0,
        "collectErrorStreak": 0,
        "recentPercents": [],
        "updatedAt": None,
        "lastResult": None,
    }
    state = load_json(state_path, default_state)

    result: dict[str, Any] = {
        "ts": now,
        "status": "OK",
        "mode": "pressure" if bool(state.get("pressureMode")) else "normal",
        "hardIssues": [],
        "actions": [],
        "metrics": {},
        "paths": {
            "stateFile": str(state_path),
            "runlog": str(runlog_path),
        },
    }

    if not workspace.exists():
        result["status"] = "DRIFT"
        result["hardIssues"] = [f"workspace_missing:{workspace}"]
        append_jsonl(runlog_path, result)
        write_json(state_path, state)
        print(json.dumps(result, ensure_ascii=True))
        return 0

    missing_files, empty_files = check_required_files(workspace, DEFAULT_REQUIRED_FILES)

    autofix_info: dict[str, Any] | None = None
    if args.autofix_missing_required and (missing_files or empty_files):
        autofix_targets = [*missing_files, *empty_files]
        autofix_info = restore_required_files_from_git(
            workspace=workspace,
            file_paths=autofix_targets,
            max_files=max(0, int(args.autofix_max_files)),
        )
        if autofix_info.get("restored"):
            result["actions"].append("autofix_required_files_restored")
        if autofix_info.get("failed"):
            result["actions"].append("autofix_required_files_partial_or_failed")

        # Re-evaluate integrity after attempted restore.
        missing_files, empty_files = check_required_files(workspace, DEFAULT_REQUIRED_FILES)

    if missing_files:
        result["hardIssues"].append("required_files_missing:" + ",".join(missing_files))
    if empty_files:
        result["hardIssues"].append("required_files_empty:" + ",".join(empty_files))

    status_payload: dict[str, Any] | None = None
    collect_error: str | None = None
    try:
        status_payload = run_status_json(args.profile, args.status_timeout_seconds)
        state["collectErrorStreak"] = 0
    except Exception as exc:
        collect_error = str(exc)
        state["collectErrorStreak"] = int(state.get("collectErrorStreak", 0) or 0) + 1

    if collect_error:
        result["metrics"] = {
            "collectErrorStreak": int(state.get("collectErrorStreak", 0) or 0),
            "autofix": autofix_info,
        }
        if int(state.get("collectErrorStreak", 0) or 0) >= 2:
            result["status"] = "DRIFT"
            result["hardIssues"].append(f"status_unavailable:{collect_error}")
        else:
            result["status"] = "WARN"
            result["actions"].append("status_collect_retry_pending")

        state["updatedAt"] = now
        state["lastResult"] = result
        append_jsonl(runlog_path, result)
        write_json(state_path, state)
        print(json.dumps(result, ensure_ascii=True))
        return 0

    main_session = pick_main_session(status_payload or {})
    if not main_session:
        result["hardIssues"].append("main_session_not_found")

    percent_used = parse_percent((main_session or {}).get("percentUsed"))
    total_tokens = (main_session or {}).get("totalTokens")
    context_tokens = (main_session or {}).get("contextTokens")

    recent_percents = state.get("recentPercents")
    if not isinstance(recent_percents, list):
        recent_percents = []
    recent_percents = [float(v) for v in recent_percents if isinstance(v, (int, float))]

    if percent_used is not None:
        recent_percents.append(percent_used)
    if len(recent_percents) > 20:
        recent_percents = recent_percents[-20:]

    baseline_percent = float(statistics.median(recent_percents)) if recent_percents else (percent_used or 0.0)
    ratio = None
    if percent_used is not None and baseline_percent > 0:
        ratio = float(percent_used / baseline_percent)

    pressure_mode = bool(state.get("pressureMode", False))
    high_signal = False
    if percent_used is not None:
        high_signal = (
            percent_used >= float(args.high_watermark)
            or (
                ratio is not None
                and percent_used >= float(args.min_percent_for_spike)
                and ratio >= float(args.spike_ratio)
            )
        )

    if high_signal and not pressure_mode:
        pressure_mode = True
        result["actions"].append("enter_pressure_mode")

    clean_streak = int(state.get("cleanStreak", 0) or 0)
    if pressure_mode:
        no_hard = len(result["hardIssues"]) == 0
        if no_hard and percent_used is not None and percent_used <= float(args.recovery_watermark):
            clean_streak += 1
        else:
            clean_streak = 0

        if clean_streak >= int(args.recovery_checks):
            pressure_mode = False
            clean_streak = 0
            result["actions"].append("exit_pressure_mode")

    # Critical context pressure is treated as hard drift only when confirmed twice.
    if percent_used is not None and percent_used >= float(args.critical_watermark):
        confirm_percent: float | None = None
        try:
            confirm_payload = run_status_json(args.profile, args.status_timeout_seconds)
            confirm_main = pick_main_session(confirm_payload)
            confirm_percent = parse_percent((confirm_main or {}).get("percentUsed"))
        except Exception:
            confirm_percent = None

        if confirm_percent is not None and confirm_percent >= float(args.critical_watermark):
            result["hardIssues"].append(
                f"critical_context_pressure_confirmed:{percent_used:.1f}->{confirm_percent:.1f}"
            )
        else:
            result["actions"].append("critical_spike_unconfirmed")

    result["mode"] = "pressure" if pressure_mode else "normal"
    result["metrics"] = {
        "percentUsed": percent_used,
        "baselinePercentUsed": round(baseline_percent, 2) if baseline_percent is not None else None,
        "ratioToBaseline": round(ratio, 3) if ratio is not None else None,
        "totalTokens": total_tokens,
        "contextTokens": context_tokens,
        "collectErrorStreak": int(state.get("collectErrorStreak", 0) or 0),
        "autofix": autofix_info,
    }

    if result["hardIssues"]:
        result["status"] = "DRIFT"
    elif high_signal:
        # High signal is expected in pressure mode; keep this low-noise.
        result["status"] = "OK"

    state["pressureMode"] = pressure_mode
    state["cleanStreak"] = clean_streak
    state["recentPercents"] = recent_percents
    state["updatedAt"] = now
    state["lastResult"] = result

    append_jsonl(runlog_path, result)
    write_json(state_path, state)

    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
