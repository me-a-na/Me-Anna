#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_sdk_session_shell as sdk_session_shell


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def _write_session_index(index_path: pathlib.Path, session_key: str, session_id: str, session_file: pathlib.Path) -> None:
    index_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        session_key: {
            "sessionId": session_id,
            "sessionFile": str(session_file),
            "updatedAt": "2026-04-02T00:00:00Z",
        }
    }
    index_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    root = pathlib.Path(tempfile.mkdtemp(prefix="sdk-session-shell-"))
    config = {
        "mainStateRoot": str(root / "main-root"),
        "backvoiceStateRoot": str(root / "backvoice-root"),
        "syntheticMainSessionKeyPrefix": "anon:sdk-gateway-main:",
        "syntheticBackvoiceSessionKeyPrefix": "agent:backvoice:sdk-handshake:",
        "liveMainTransportEnabled": True,
        "liveBackvoiceTransportEnabled": True,
    }

    shell = sdk_session_shell.build_lane_session_shell(config, lane="backvoice", request_id="req-session-shell")
    cleanup_plan = shell.get("cleanupPlan") if isinstance(shell.get("cleanupPlan"), dict) else {}
    expect(str(shell.get("sessionShellVersion") or "") == sdk_session_shell.SESSION_SHELL_VERSION, "session shell should expose the session shell version", failures)
    expect(str(shell.get("sessionKey") or "").startswith("agent:backvoice:sdk-handshake:"), "session shell should use the configured session key prefix", failures)

    state_root = pathlib.Path(str(cleanup_plan.get("stateRoot") or ""))
    index_path = state_root / "agents" / "backvoice" / "sessions" / "sessions.json"
    session_key = str(shell.get("sessionKey") or "")
    session_id = "session-shell-1"
    session_file = index_path.parent / f"{session_id}.jsonl"
    session_file.parent.mkdir(parents=True, exist_ok=True)
    session_file.write_text("[]\n", encoding="utf-8")
    _write_session_index(index_path, session_key, session_id, session_file)

    residue_before = sdk_session_shell.session_residue_state({**cleanup_plan, "sessionId": session_id})
    expect(bool(residue_before.get("sessionResidueObserved")), "session residue should be observed before cleanup", failures)

    cleaned = sdk_session_shell.cleanup_session({**cleanup_plan, "sessionId": session_id})
    expect(bool(cleaned.get("cleanupObserved")), "cleanup should be observed", failures)
    expect(not bool(cleaned.get("sessionResidueObserved")), "cleanup should remove residue", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: sdk session shell selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
