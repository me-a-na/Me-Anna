# Phase A Slice 1 — Source-level latency telemetry

## Change summary
- Added compact per-cycle timing markers in `brain/tools/body_v1_tick_once.py`:
  - `wakeAt`
  - `planSelectAt`
  - `toolFinishAt`
  - `persistFinishAt`
  - `nextWakeScheduledAt`
- Added low-noise delta metrics:
  - `wakeToPlanSelectMs`
  - `planSelectToToolFinishMs`
  - `toolFinishToPersistFinishMs`
  - `wakeToPersistFinishMs`
- Loop mode now includes `latency.sleepSeconds` and always sets a next wake schedule if missing.
- Verifier / rollback constraints unchanged.

## Evidence
- Hardening report PASS: `brain/_state/reports/body-v1-hardening-report-2026-02-27_031719.json`
- Continuity gate PASS: `python brain/tools/continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40`
- Source touched: `brain/tools/body_v1_tick_once.py`
