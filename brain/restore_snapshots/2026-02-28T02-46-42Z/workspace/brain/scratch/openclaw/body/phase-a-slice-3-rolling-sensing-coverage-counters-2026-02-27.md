# Phase A Slice 3 — rolling sensing coverage counters

## Change summary
- Added lightweight rolling sensing coverage counters in `brain/tools/body_v1_tick_once.py`.
- Tracks per-window/day acquisition counts for:
  - runtime snapshot surfaces
  - soak snapshot surfaces
  - integrity snapshot surfaces
- Emits counters in low-noise output fields:
  - `run.result.sensingCoverage`
  - `body.sensingCoverageWindow`
  - `body.sensingCoverageDay`
- Safety/verifier behavior unchanged.

## Evidence
- py_compile PASS: `brain/tools/body_v1_tick_once.py`
- Hardening PASS: `brain/_state/reports/body-v1-hardening-report-2026-02-27_032244.json`
- Continuity PASS: `python brain/tools/continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40`
