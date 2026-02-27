# SQLite Non-Forced Fallback Alert Rule (2026-02-27)

## Rule implemented

`brain/tools/continuity_stage_gate_report.py` now enforces an alert threshold over a tail window of eligible continuity runs:

- `--nonforced-fallback-window-runs` (default: `120`)
- `--max-nonforced-fallback` (default: `2`)

A `json_fallback` row is treated as **forced** only when fallback reason includes `forced_drill`.
All other fallback reasons count as **non-forced** and trigger FAIL when threshold is exceeded.

## Current validation

Command:

`python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`

Result: PASS

- window runs: 120
- fallbackCount: 6
- forcedFallbackCount: 6
- nonForcedFallbackCount: 0
