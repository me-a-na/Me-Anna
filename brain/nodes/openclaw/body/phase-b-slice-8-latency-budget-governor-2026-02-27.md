# Phase B Slice 8 — Latency Budget Governor Increment (2026-02-27)

## Change summary
Implemented B8 in `brain/tools/body_v1_tick_once.py` with bounded, telemetry-first behavior:

- Added rolling latency budget state (`body/latency_budget`) with normalization and persistence.
- Added latency budget constants and bounded defaults:
  - target: `45000ms`
  - rolling window: `12` runs
  - persistent breach threshold: `3`
  - early-attention bounded cap: `10s`
- Added `apply_latency_budget_state(...)`:
  - tracks `recentWakeToPersistMs`
  - computes `rollingP95Ms`
  - flags `currentBreach` / `rollingBreach`
  - maintains persistent `breachStreak`
  - enables bounded `earlyAttentionCyclesRemaining`
- Emitted latency-budget telemetry in all output paths:
  - idle / deferred / budget-gated outputs include `body.latencyBudget`
  - executed run output includes `body.latencyBudget`
  - run result includes `result.latencyBudget`
- Added bounded early-attention wake behavior in loop mode:
  - `decide_sleep_seconds(...)` now applies a max sleep cap when `latencyBudget.earlyAttentionActive=true`.
- Added persistent-breach strong signal:
  - `latency_budget_breach_persistent` when early-attention is active.

## Validation pack
All required checklist validations PASS:

1. `python -m py_compile brain/tools/body_v1_tick_once.py` ✅
2. `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"` ✅
   - `status: PASS`
   - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_140737.json`
3. `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40` ✅
   - `status: PASS`
4. `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts` ✅
   - `integrityCheck: ok`, `quickCheck: ok`, `journalMode: wal`

## Spot evidence
Dry-run output now includes `body.latencyBudget` with expected fields (`targetMs`, `rollingP95Ms`, `breachStreak`, `earlyAttentionActive`, etc.).
