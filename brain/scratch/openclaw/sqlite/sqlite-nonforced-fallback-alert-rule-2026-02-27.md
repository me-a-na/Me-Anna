---
id: openclaw/sqlite/sqlite-nonforced-fallback-alert-rule-2026-02-27
title: "SQLite non-forced fallback alert rule enforced (window=120, max=2)"
kind: Decision
status: active
scope: project
tags: [openclaw, sqlite, continuity, fallback, gate]
created_at: 2026-02-27T18:35:00Z
updated_at: 2026-02-27T18:35:00Z
ttl_days: 30
promote_hint: true
confidence: 0.93
sources: [brain/tools/continuity_stage_gate_report.py, TASKLIST.md, docs/SQLITE_CONVERGENCE_PRIORITY_PLAN.md, tool-output]
---

# SQLite Non-Forced Fallback Alert Rule (2026-02-27)

## Durable decision

`brain/tools/continuity_stage_gate_report.py` enforces a non-forced fallback guardrail over a tail window of eligible continuity runs:

- `--nonforced-fallback-window-runs` (default: `120`)
- `--max-nonforced-fallback` (default: `2`)

`json_fallback` rows count as **forced** only when `continuityReadFallbackReason` includes `forced_drill`.
All other fallback reasons count as **non-forced** and fail the gate when threshold is exceeded.

## Validation snapshot at rollout

Command:

`python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`

Result at rollout: PASS

- window runs: 120
- fallbackCount: 6
- forcedFallbackCount: 6
- nonForcedFallbackCount: 0
