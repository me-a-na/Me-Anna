# Phase A Slice 5 — freshness-age metrics + anomaly-priority wake hints

## Change summary
- Added compact surface freshness metrics (runtime/soak/integrity) in `brain/tools/body_v1_tick_once.py`:
  - latest sample age seconds
  - stale flag vs bounded threshold (`thresholdSeconds`, bounded 60..3600)
- Added wake-priority bias hints:
  - `wakePriorityHint` (`elevated` when stale/anomalous, else `normal`)
  - loop sleep policy now treats freshness wake bias as minimum-sleep trigger while preserving cap <=60s.
- Telemetry kept low-noise and safety/verifier/rollback behavior unchanged.

## Evidence
- py_compile PASS: `brain/tools/body_v1_tick_once.py`
- Hardening PASS: `brain/_state/reports/body-v1-hardening-report-2026-02-27_033102.json`
- Continuity PASS: `python brain/tools/continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40`
