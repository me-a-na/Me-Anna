---
id: openclaw/sqlite/sqlite-priority-s0-baseline-2026-02-27
title: SQLite-priority S0 baseline captured; S1 armed pending gateway restart
type: note
kind: Scratch
status: active
scope: project
tags: [openclaw, sqlite, convergence, baseline, s0]
created_at: 2026-02-27T18:18:00+02:00
updated_at: 2026-02-27T18:18:00+02:00
confidence: 0.91
sources: [tool-verification]
---

## Summary
Started SQLite-priority execution immediately and captured S0 baseline evidence.

Current runtime still shows continuity canary effectively at 100% selection (all matrix probes selected).
Config file is pre-armed for S1 (`continuitySqliteReadCanaryPercent=10`) but runtime has **not** adopted it yet (restart required).

## Baseline checks run

1) Gateway/agent health
- `openclaw.cmd --profile fastlane status --json`
- Result: gateway reachable (`ws://127.0.0.1:18790`), profile alive.

2) Continuity stage gate
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40`
- Result: PASS (`scopedCount=330`, `modeCounts={json_fallback:12, sqlite_canary:318}`, `canarySelectedCount=330`, overlap/drift/missing all green)

3) Integrity + structural/continuity matrix + policy + promotion readiness
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts` -> PASS
- `python brain/tools/sqlite_structural_matrix.py --workspace "C:\OpenClaw Brain FastLane\workspace"` -> PASS
- `python brain/tools/sqlite_continuity_matrix.py --workspace "C:\OpenClaw Brain FastLane\workspace"` -> PASS (all 8 probes selected sqlite_canary)
- `python brain/tools/policy_tuner_eval_suite.py --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8` -> PASS
- `python brain/tools/phase9_promotion_readiness.py --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8` -> PASS

4) Sovereignty validator
- `python brain/tools/sqlite_sovereignty_drill.py --workspace "C:\OpenClaw Brain FastLane\workspace" --surface both --prompt-token freshsovereignty20260227 --max-gap-rows 20`
- Result: PASS (forced row 2536 -> recovery row 2538)

5) Shadow parity snapshot
- `brain/_state/sqlite-shadow-parity.json`
- Result: structural parity=true, continuity parity=true.

## S1 arm status
- Config file edited: `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`
  - `plugins.entries.brain-autorecall.config.continuitySqliteReadCanaryPercent = 10`
- Runtime still emitting 100%-selected behavior; therefore S1 activation is pending gateway lifecycle restart/reload.

## Next action
Execute gateway restart at operator-approved timing, then rerun continuity matrix/stage gate to verify low-percent canary behavior for S1 evidence.
