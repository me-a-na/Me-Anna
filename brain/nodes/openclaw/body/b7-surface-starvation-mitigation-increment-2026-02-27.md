## B7 Increment — Surface Starvation Mitigation (2026-02-27)

### Scope
Executed one safe BODY-only increment for checklist item **B7** in `brain/tools/body_v1_tick_once.py`.

### Change Summary
- Added explicit starvation telemetry primitives:
  - `STARVATION_FORCE_AGE_MINUTES` (per-surface age thresholds)
  - `STARVATION_FORCE_STREAK` (bounded consecutive-starvation trigger)
- Extended sensing-fusion persistent state:
  - `starvationStreakBySurface`
  - `lastForcedAttentionAt`
- Extended `build_sensing_fusion_snapshot(...)` with explicit starvation outputs:
  - `ageStarvationSurfaces`
  - `starvationAgeMinutesBySurface`
  - `starvationThresholdMinutesBySurface`
  - `starvationStreakBySurface`
  - `starvationForcedAttention`
  - `starvationForcedAttentionSurfaces`
- Added bounded forced-attention path:
  - When true starvation persists, emits strong signal `surface_starvation_forced_attention`
  - Emits per-surface signal `surface_starvation:<surface>`
  - Wake hint now elevates on starvation-forced-attention.

### Safety/Boundedness
- Telemetry-first expansion only; no unsafe mutation-path expansion.
- Forced attention is signal-level bounded behavior integrated into existing wake/strong-signal path.
- Existing constitution floors and verifier constraints unchanged.

### Validation Pack (required)
- `python -m py_compile brain/tools/body_v1_tick_once.py` ✅
- `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"` ✅ PASS
  - Report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_130558.json`
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40` ✅ PASS
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts` ✅ PASS

### Outcome
B7 acceptance conditions satisfied for this increment:
- `sensingFusion` now exposes explicit starvation telemetry.
- Wake/strong-signal behavior now reacts to true starvation.
- Validation pack PASS.
