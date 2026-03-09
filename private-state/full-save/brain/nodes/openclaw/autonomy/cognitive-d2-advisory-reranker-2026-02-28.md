---
id: openclaw/autonomy/cognitive-d2-advisory-reranker-2026-02-28
title: Cognitive D2 advisory priority reranker implementation
type: scratch
status: active
created_at: 2026-02-28
tags: [openclaw, autonomy, cognitive-loop, d2]
updated_at: 2026-02-28T13:05:50.169Z
---

## Summary
Implemented deterministic D2 advisory-only re-ranker in `brain/tools/cognitive_d0_tick.py` with no mutation authority changes.

## What changed
- Added deterministic ranked advisory action generation from existing `signals`, `pressures`, `telemetry`, and open-loop count.
- Added output file write: `brain/_state/body/cognitive-advisory.json`.
- Updated `cognitive-latest.md` renderer with `## Ranked advisory actions` section.
- Preserved safety envelope: `riskBudget.mutationAllowance` remains `none`; advisory payload includes `authority: advisory_only`.

## Validation pack
- `continuity_stage_gate_report.py --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2` => PASS
- `body_v1_hardening_report.py` => PASS (`brain/_state/reports/body-v1-hardening-report-2026-02-28_130455.json`)
- `sqlite_integrity_check.py --include-counts` => PASS
- `learning_done_done_report.py` => PASS (`brain/_state/reports/learning-done-done-2026-02-28T13-04-58.058161Z.json`)

## Output evidence paths
- `brain/_state/body/cognitive-advisory.json`
- `brain/_state/body/cognitive-latest.md`
- `TASKLIST.md`
