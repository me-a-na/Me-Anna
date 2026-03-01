# Phase A Slice 2 — cadence floor guard

## Change summary
- Added bounded cadence floor checks for `heartbeat_check` and `internal_voice_tick` in `brain/tools/body_v1_tick_once.py`.
- Added compact cadence telemetry fields:
  - `floorMinutes`, `allowedDriftMinutes`, `actualMinutes`, `driftMinutes`, `dueLatenessMinutes`, `driftBreached`
- Surfaced cadence summary fields in body output:
  - `cadenceFloorMinutes`, `cadenceDriftMinutes`, `cadenceDueLatenessMinutes`, `cadenceDriftBreached`
- Preserved verifier / rollback behavior unchanged.
- Minimal safety fix during validation: cadence drift telemetry is scoped to heartbeat/internal-voice only to keep non-novel backoff behavior intact for unrelated plans.

## Evidence
- py_compile PASS: `brain/tools/body_v1_tick_once.py`
- Hardening report PASS: `brain/_state/reports/body-v1-hardening-report-2026-02-27_032012.json`
- Continuity gate PASS: `python brain/tools/continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40`
