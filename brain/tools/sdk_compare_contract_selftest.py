#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import sqlite3
import tempfile

import me_anna_sdk_compare_contract as sdk_compare


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="sdk-compare-contract-"))
    db_path = workspace / "brain" / "_state" / "brain.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            """
            CREATE TABLE turn_plans(
              turn_id TEXT PRIMARY KEY,
              session_key TEXT NOT NULL,
              prompt_preview TEXT NOT NULL,
              visibility_class TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            "INSERT INTO turn_plans(turn_id, session_key, prompt_preview, visibility_class, updated_at) VALUES (?, ?, ?, ?, ?)",
            ("visible-turn", "agent:main:telegram:direct:685428367", "Normal operator turn.", "operator_visible", "2026-04-02T10:00:00Z"),
        )
        conn.commit()
    finally:
        conn.close()

    guard = sdk_compare.normalize_handshake_guard_state(
        workspace=workspace,
        before_latest_turn_id="visible-turn",
        main_request_id="req-main",
        backvoice_request_id="req-backvoice",
        cleanup_observed=True,
        session_residue_observed=False,
    )
    expect(guard.get("artifactLeak") is False, "clean workspace should show no artifact leak", failures)
    expect(guard.get("visibleLeak") is False, "clean workspace should show no visible leak", failures)
    expect(bool(guard.get("providerEnvelopeVersion")), "guard state should carry provider envelope version", failures)

    turn_dir = workspace / "brain" / "_state" / "lifecycle" / "turn-state"
    turn_dir.mkdir(parents=True, exist_ok=True)
    visible_artifact = {
        "plan": {
            "promptPreview": "[SDK-1 hidden synthetic main handshake]\nleak",
            "originClass": "operator",
            "visibilityClass": "operator_visible",
        }
    }
    (turn_dir / "leak.json").write_text(json.dumps(visible_artifact, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    leak_state = sdk_compare.artifact_leak_state(workspace)
    expect(leak_state.get("artifactLeak") is True, "visible SDK artifact should be detected", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: sdk compare contract selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
