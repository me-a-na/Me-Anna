# Phase B sensing fusion slice 1 (safe)

## Change summary
- Added `build_sensing_fusion_snapshot(...)` in `brain/tools/body_v1_tick_once.py`.
- Fusion snapshot combines three sensing surfaces (`runtime`, `soak`, `integrity`) using:
  - stale/anomalous surface counts from `surfaceFreshness`
  - rolling sensing coverage total (`coverageWindowTotal`)
  - strong signal count
- Emits compact fusion telemetry:
  - `healthScore` (0-100)
  - `staleSurfaces`
  - `anomalousSurfaces`
  - `signalCount`
  - `urgency`
  - `wakeBiasRequired`
- Added fusion output to both:
  - `run.result.sensingFusion`
  - `body.sensingFusion`
- Wake hint now derives from fusion (`wakeBiasRequired`) + strong signals.

## Validation
- `python -m py_compile C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py --workspace C:\OpenClaw Brain FastLane\workspace` -> PASS
  - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_054803.json`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40` -> PASS

## Safety
- No verifier/rollback policy weakening.
- No cadence cap/floor broadening.
- Read-only sensing aggregation only.
