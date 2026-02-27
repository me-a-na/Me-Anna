# Phase B slice 5 — adaptive wake latency tightening (2026-02-27)

## Objective
Advance body-only evolution by tightening awareness cadence when sensing-fusion health degrades, while preserving existing safety floors (rollback-first immutable, verifier required, capped sleep envelope).

## Change
Updated `brain/tools/body_v1_tick_once.py` in `decide_sleep_seconds(...)`:

- Keep hard awareness cap at 60s.
- Treat sensing-fusion wake bias as equivalent to surface freshness wake bias.
- Force minimum sleep when fusion urgency is `high`.
- Add bounded adaptive sleep cap for degraded fusion:
  - urgency `medium` or healthScore <= 80 -> cap at 30s
  - coverageImbalance >= 3 -> cap at 20s
- Preserve fail/strong-signal immediate wake behavior and all existing floors.

## Safety posture
- No changes to constitution floors/caps.
- No verifier disable/degrade path changes.
- No rollback mode changes.
- No mutation pipeline changes.

## Validation
- `python -m py_compile brain/tools/body_v1_tick_once.py` -> PASS
- `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"` -> PASS
  - report: `brain/_state/reports/body-v1-hardening-report-2026-02-27_124011.json`
  - drills: `brain/_state/body/drills/body-v1-hardening-2026-02-27_124011`
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40` -> PASS
  - scopedCount: 284
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts` -> PASS

## Next action
Run next body slice to improve sensing breadth quality (surface-specific starvation mitigation) while keeping the same strict validation pack.
