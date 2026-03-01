# Phase B slice 6 (wake hint elevation on coverage skew)

## Change summary
- Updated `derive_wake_priority_hint(...)` in `brain/tools/body_v1_tick_once.py`.
- `wakePriorityHint` now elevates when `sensingFusion.coverageSkewed` is true, in addition to existing triggers (`wakeBiasRequired`, strong signals, `urgency == high`).
- No verifier floors, rollback-first mode, or mutation safety constraints were changed.

## Why this is safe
- Telemetry-only escalation path; does not mutate scheduler state by itself.
- Uses already-computed bounded fusion signal (`coverageSkewed`) from existing sensing-fusion snapshot.
- Keeps prior elevated conditions intact; only adds a conservative early-attention signal.

## Validation evidence
- `python -m py_compile C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py` ✅
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py --workspace C:\OpenClaw Brain FastLane\workspace` ✅ PASS
  - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_124551.json`
  - drill root: `brain/_state/body/drills/body-v1-hardening-2026-02-27_124551`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py --workspace C:\OpenClaw Brain FastLane\workspace --stage active --min-runs 40` ✅ PASS
  - scopedCount: 286
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_integrity_check.py --workspace C:\OpenClaw Brain FastLane\workspace --include-counts` ✅ PASS
