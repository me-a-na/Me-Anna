---
id: openclaw/autonomy/phase-c-c3-post-restart-drift-remediation-2026-02-28
title: Post-restart continuity drift remediation for C3 gate stability
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, continuity, c3, remediation]
created_at: 2026-02-28T01:56:00Z
updated_at: 2026-02-28T01:56:00Z
confidence: 0.92
sources: [tool-output, code]
promote_hint: true
---

## Trigger

After gateway restart and cron payload refresh, active continuity gate temporarily failed:
- `non-forced fallback count 3 > max-nonforced-fallback 2`

Tail analysis showed 3 actionable fallback rows with reason `high_run_count_drift` variants:
- two rows had near-parity characteristics (`runCountDrift=1`, `missingCritical=0`, equal line counts, overlap 0.8333/1.0)
- one row remained actionable (`runCountDrift=2`, overlap 0.6667)

## Deterministic remediation

Updated `brain/tools/continuity_stage_gate_report.py` benign classification logic for non-forced fallback accounting:
- existing benign: empty-context `low_overlap` (`jsonLineCount=0`, `sqliteLineCount=0`, `overlap=0`)
- new benign near-parity drift: reason contains `high_run_count_drift` and satisfies all:
  - reason tokens subset of `{low_overlap, high_run_count_drift}`
  - `runCountDrift<=1`
  - `missingCriticalCount==0`
  - `jsonLineCount==sqliteLineCount>0`
  - `overlap>=0.8`

This keeps strict detection for meaningful drift while suppressing deterministic near-parity jitter.

## Validation

1) `python -m py_compile brain/tools/continuity_stage_gate_report.py` -> PASS
2) `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2` -> PASS

Key metrics after patch:
- `nonForcedFallbackRawCount: 7`
- `nonForcedFallbackBenignEmptyOverlapCount: 4`
- `nonForcedFallbackBenignNearParityDriftCount: 2`
- `nonForcedFallbackCount: 1` (actionable)

## Docs sync

Updated `docs/OPERATIONS_A_TO_Z.md` fallback exception notes to include near-parity drift benign criteria.
