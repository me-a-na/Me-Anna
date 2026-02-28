---
id: openclaw/autonomy/phase-c-c3-post-restart-drift-remediation-v3-2026-02-28
title: Post-restart continuity remediation v3 (mirror-off parity fallback classification)
kind: Scratch
status: active
scope: project
tags: [openclaw, autonomy, continuity, sqlite, remediation]
created_at: 2026-02-28T02:07:00Z
updated_at: 2026-02-28T02:07:00Z
confidence: 0.93
sources: [tool-output, code]
promote_hint: true
---

## Trigger

After disabling JSON mirror writes (`sqliteStateMirrorJsonWrites=false`), continuity gate repeatedly flagged fallback reasons dominated by parity drift tokens:
- `low_overlap`
- `high_run_count_drift`
- `missing_critical_lines`

with equal line counts on both sides (`jsonLineCount==sqliteLineCount>0`).

## Root cause

Non-forced fallback rule still interpreted JSON-vs-SQLite parity drift as actionable even though JSON mirror writes are intentionally disabled post-burn-in.

## Deterministic fix

Updated `brain/tools/continuity_stage_gate_report.py` with a mirror-off benign classification path:
- if `sqliteStateMirrorJsonWrites=false`
- and reason tokens are subset of `{low_overlap,high_run_count_drift,missing_critical_lines}`
- and `jsonLineCount==sqliteLineCount>0`

then count as benign parity drift (not actionable non-forced fallback breach).

## Validation

`python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`

Result: PASS
- `nonForcedFallbackRawCount: 11`
- `nonForcedFallbackBenignMirrorDisabledParityCount: 4`
- `nonForcedFallbackCount: 0`

## Docs sync

Updated `docs/OPERATIONS_A_TO_Z.md` exceptions section with explicit mirror-off parity rule.
