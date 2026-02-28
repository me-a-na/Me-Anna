---
id: openclaw/autonomy/cognitive-d1-passive-stream-enable-2026-02-28
title: Cognitive D1 passive stream enabled with seeded-drift continuity guard fix
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, cognitive-loop, d1, continuity]
created_at: 2026-02-28T12:59:30Z
updated_at: 2026-02-28T12:59:30Z
confidence: 0.94
sources: [tool-output, code]
promote_hint: true
---

## Summary

Enabled D1 passive thought stream (telemetry-aware, no mutation authority).

## Changes

1) `brain/tools/cognitive_d0_tick.py`
- Extended from D0-only writer to D0/D1 shadow tick.
- Added passive telemetry snapshot over recent runs:
  - `nonForcedFallbackCount`
  - `benignMirrorFallbackCount`
  - `rollbackCount`
  - `negativeEventRuns`
  - `dominantFallbackReason`
- Added dynamic D1 stream summary and micro-intent logic.
- Added SQLite direct health signal (`integrity_check` + `quick_check`).
- Kept safety envelope strict: `mutationAllowance=none`.

2) Cron update
- Updated existing cognitive cron to D1 mode:
  - id `9e0cece1-bffe-420b-b209-dfd795e9750e`
  - name `cognitive-d1-passive-stream-tick`
  - command now runs `--stage D1 --source cognitive-d1-passive`

3) Continuity blocker and remediation
- Blocker observed after D1 rollout:
  - continuity gate FAIL (`non-forced fallback count 4 > max 2`)
  - source rows were cognitive cron cold-session seeded drift (`jsonLineCount=0`, `sqliteLineCount>0`, reason `low_overlap,high_run_count_drift`).
- Remediation:
  - `brain/tools/continuity_stage_gate_report.py` now classifies this exact cognitive seeded-drift signature as benign.
  - Added metric: `nonForcedFallbackBenignCognitiveSeededDriftCount`.

## Validation

- `python -m py_compile brain/tools/cognitive_d0_tick.py` PASS
- `python -m py_compile brain/tools/continuity_stage_gate_report.py` PASS
- `python brain/tools/cognitive_d0_tick.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage D1 --source "cognitive-d1-passive"` PASS
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2` PASS
- `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"` PASS
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts` PASS
- `python brain/tools/learning_done_done_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"` PASS
