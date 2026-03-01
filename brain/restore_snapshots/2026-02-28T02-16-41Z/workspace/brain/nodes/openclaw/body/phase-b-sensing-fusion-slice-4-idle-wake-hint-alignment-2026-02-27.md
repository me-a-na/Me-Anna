# Phase B sensing fusion slice 4 (idle wake-hint alignment)

## Change summary
- Added `derive_wake_priority_hint(...)` in `brain/tools/body_v1_tick_once.py` so wake-priority derivation is centralized and consistent.
- Added an early-run sensing fusion snapshot (`initial_sensing_fusion_snapshot`) before plan selection using current coverage + freshness + transition signals.
- Updated all early `IDLE` payload branches to include:
  - `body.sensingFusion`
  - `body.wakePriorityHint` derived from the same fusion logic used on executed-plan paths.
- Replaced duplicated inline wake-priority logic in the executed-plan branch with the shared helper.

## Why this increment
- Previous early `IDLE` responses elevated wake only on `surfaceFreshness.anyStale`, while executed-plan responses also considered fusion urgency and strong signals.
- This slice closes that divergence and keeps operator-facing wake signals semantically aligned across idle/deferred/budget-gated outcomes.

## Validation floor
- `python -m py_compile C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py` ✅
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py --workspace C:\OpenClaw Brain FastLane\workspace` ✅ PASS
  - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_065715.json`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40` ✅ PASS

## Safety notes
- No verifier-floor reductions.
- No mutation policy broadening.
- Change is telemetry/decision-surface consistency only; bounded to wake hint computation and idle payload parity.
