#!/usr/bin/env python3
from __future__ import annotations

import sqlite3
import pathlib

import me_anna_sdk_compare_contract as sdk_compare
import me_anna_sdk_provider_envelope as sdk_envelope


WORKSPACE = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    marker_request = sdk_envelope.build_hidden_probe_request(
        model_alias="me-anna-main",
        prompt_text="hello",
        lane="main",
        request_id="guard-main",
    )
    metadata = marker_request.get("metadata") if isinstance(marker_request.get("metadata"), dict) else {}
    expect(str(metadata.get("origin_class") or "") == "synthetic_probe", "SDK hidden probe requests must force synthetic_probe", failures)
    expect(str(metadata.get("visibility_class") or "") == "hidden_synthetic", "SDK hidden probe requests must force hidden_synthetic", failures)

    db_path = WORKSPACE / "brain" / "_state" / "brain.db"
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT turn_id, prompt_preview, visibility_class
            FROM turn_plans
            WHERE prompt_preview LIKE '%[SDK-1 hidden synthetic%'
               OR prompt_preview LIKE '%[SDK-2D hidden synthetic%'
            ORDER BY updated_at DESC;
            """
        ).fetchall()
        visible_rows = [dict(row) for row in rows if str(row["visibility_class"] or "") != "hidden_synthetic"]
    finally:
        conn.close()
    expect(not visible_rows, "mainline must not retain visible SDK hidden turn_plans rows", failures)

    artifact_state = sdk_compare.artifact_leak_state(WORKSPACE)
    expect(artifact_state.get("artifactLeak") is False, "mainline artifacts must not retain visible SDK hidden residue", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: sdk contamination guard selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
