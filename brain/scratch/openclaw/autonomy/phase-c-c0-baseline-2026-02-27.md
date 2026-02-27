---
id: openclaw/autonomy/phase-c-c0-baseline-2026-02-27
title: "Phase-C C0 baseline metrics captured (awareness, fallback, wake latency)"
kind: Fact
status: active
scope: project
tags: [openclaw, autonomy, phase-c, baseline, metrics]
created_at: 2026-02-27T19:05:00Z
updated_at: 2026-02-27T19:05:00Z
ttl_days: 30
promote_hint: true
confidence: 0.9
sources: [tool-output, openclaw-status, brain/tools/continuity_stage_gate_report.py]
---

# Phase-C C0 Baseline Snapshot (2026-02-27)

## Scope

- Workspace: `C:\OpenClaw Brain FastLane\workspace`
- Runtime: fastlane gateway live on `127.0.0.1:18790`

## Baseline metrics

### Awareness cadence baseline

From `openclaw --profile fastlane status --json`:
- heartbeat cadence: `30m` (`everyMs: 1800000`)
- gateway reachable: `true`
- gateway connect latency: `40 ms`

### Fallback risk baseline

From:
`python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`

- eligible tail window: `120`
- `fallbackCount`: `6`
- `forcedFallbackCount`: `6`
- `nonForcedFallbackCount`: `0`
- overlap/drift/missing-critical all green (`overlapMin=1.0`, `runDriftMax=0`, `missingCriticalMax=0`)

### Wake/recovery latency proxy baseline

From forced drill token `phasebforce20260227`:
- forced row: `2026-02-27T18:22:30.373Z`
- recovery row: `2026-02-27T18:27:51.743Z`
- forced->recovery latency: `321s`

## C0 verdict

- C0 baseline captured.
- Rule threshold for non-forced fallback currently healthy (`0 <= 2` in last 120 eligible runs).
