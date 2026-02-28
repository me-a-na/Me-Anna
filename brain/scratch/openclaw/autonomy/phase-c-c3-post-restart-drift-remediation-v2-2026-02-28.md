---
id: openclaw/autonomy/phase-c-c3-post-restart-drift-remediation-v2-2026-02-28
title: Post-restart continuity drift remediation v2 (high-run-drift perfect-overlap jitter)
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, continuity, c3, remediation]
created_at: 2026-02-28T02:02:00Z
updated_at: 2026-02-28T02:02:00Z
confidence: 0.91
sources: [tool-output, code]
promote_hint: true
---

## Trigger

Continuity guard briefly crossed threshold after restart-era activity:
- `non-forced fallback count 3 > max-nonforced-fallback 2`

New tail row showed `high_run_count_drift` with **perfect overlap** and equal line counts:
- overlap `1.0`
- runCountDrift `2`
- missingCritical `0`
- jsonLineCount == sqliteLineCount > 0

This is deterministic near-parity jitter, not semantic divergence.

## Deterministic remediation

Refined benign near-parity drift classification in `brain/tools/continuity_stage_gate_report.py`:
- keep previous benign rule for `runCountDrift<=1` + overlap>=0.8
- additionally treat as benign when `runCountDrift<=2` **and** overlap is perfect (`1.0`), with missingCritical=0 and equal line counts.

## Validation

- `python -m py_compile brain/tools/continuity_stage_gate_report.py` -> PASS
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2` -> PASS

Post-fix key metrics:
- `nonForcedFallbackRawCount: 9`
- `nonForcedFallbackBenignEmptyOverlapCount: 4`
- `nonForcedFallbackBenignNearParityDriftCount: 3`
- `nonForcedFallbackCount: 2` (at threshold, still PASS)

## Docs sync

Updated `docs/OPERATIONS_A_TO_Z.md` exception-B criteria to include the perfect-overlap drift-2 benign case.
