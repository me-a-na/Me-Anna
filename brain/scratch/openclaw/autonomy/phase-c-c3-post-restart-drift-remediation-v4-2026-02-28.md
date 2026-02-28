---
id: openclaw/autonomy/phase-c-c3-post-restart-drift-remediation-v4-2026-02-28
title: Continuity gate canary-quality metric handling for fallback-only windows
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, continuity, remediation]
created_at: 2026-02-28T11:30:00Z
updated_at: 2026-02-28T11:30:00Z
confidence: 0.92
sources: [tool-output, code]
promote_hint: true
---

## Trigger

Continuity gate reported FAIL in fallback-only window despite non-forced fallback count being benign/zero-actionable:
- `modeCounts: {json_fallback: 120}`
- `nonForcedFallbackCount: 0`
- failure: `overlap min 0.0000 < 1.0`

## Root cause

`continuity_stage_gate_report.py` computed overlap/drift/missing quality metrics only from non-fallback canary rows, but defaulted those aggregates to zero when no canary rows existed, creating false FAIL (`overlap min < threshold`).

## Fix

Updated gate metric handling:
- `overlapMin`, `overlapAvg`, `runDriftMax`, `missingCriticalMax` become `null` when `comparedCanaryCount==0`.
- quality failure checks for overlap/drift/missing now run only when respective canary aggregates exist.
- added explicit metric `comparedCanaryCount` for transparency.

## Validation

`python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`

Result: PASS
- `comparedCanaryCount: 0`
- `overlapMin: null`
- `nonForcedFallbackCount: 0`
