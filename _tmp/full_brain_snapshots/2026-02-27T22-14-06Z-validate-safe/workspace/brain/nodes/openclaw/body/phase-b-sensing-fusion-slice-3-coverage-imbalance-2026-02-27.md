# Phase B sensing fusion slice 3 (coverage imbalance signal)

## Change summary
- Extended `build_sensing_fusion_snapshot(...)` in `brain/tools/body_v1_tick_once.py` with per-surface coverage fusion metrics:
  - `coverageWindowBySurface`
  - `coverageImbalance`
  - `coverageSkewed`
- Added bounded health penalty when sensing coverage is skewed (`imbalance >= 3`) to surface asymmetric observation risk while preserving existing stale/anomalous weighting.
- Updated wake hint derivation to elevate on fusion `urgency == "high"` in addition to existing wake-bias/strong-signal triggers.

## Validation
- `python -m py_compile C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py` ✅
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py --workspace C:\OpenClaw Brain FastLane\workspace` ✅ PASS
  - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_062645.json`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40` ✅ PASS

## Safety
- No verifier/rollback policy changes.
- No unsafe mutation-path broadening.
- Fusion refinement is bounded and telemetry-first, with conservative wake-elevation gating.
