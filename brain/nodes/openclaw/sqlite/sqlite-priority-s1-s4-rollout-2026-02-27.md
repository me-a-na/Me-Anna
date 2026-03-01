# SQLite Priority Rollout S1->S4 Evidence (2026-02-27)

## Scope

- Workspace: `C:\OpenClaw Brain FastLane\workspace`
- Profile: `fastlane`
- Objective: complete continuity rollout stages S1 (10%) -> S2 (50%) -> S3 (100% + sovereignty drill) -> S4 readiness pack.

## Runtime correction event (S3)

Issue observed: continuity remained at 50% despite config set to 100%.

Resolution evidence:

- `openclaw.cmd config get "plugins.entries.brain-autorecall.config.continuitySqliteReadCanaryPercent"` -> `100`
- Listener process after operator restart:
  - PID `428508`
  - command line includes `openclaw ... --profile fastlane gateway run --port 18790 --bind loopback`
- `openclaw.cmd --profile fastlane status --json` gateway reachable on `ws://127.0.0.1:18790`

## S1/S2 continuity rollout evidence (from run-log matrix windows)

Run-log sampling over `zalouser` matrix prompts shows stage windows with expected percentages/modes:

- continuity pct `10`: `sqlite_canary` and `json_primary` mixed (with limited `json_fallback`), window ending near `2026-02-27T16:51:44.454Z`
- continuity pct `50`: `sqlite_canary` and `json_primary` mixed, window `2026-02-27T16:57:36.986Z` -> `2026-02-27T17:03:57.510Z`
- structural remained effectively canary-selected during rollout windows.

## S3 (100%) verification

Commands:

- `python brain/tools/run_sqlite_matrix_prompts.py --profile fastlane --stage S3R2 --timeout 180`
- `python brain/tools/sqlite_rollout_stage_probe.py --workspace "C:\OpenClaw Brain FastLane\workspace" --expect-continuity-percent 100 --expect-structural-percent 100`

Result: PASS with all 8 probes at continuity=100 / structural=100, mode `sqlite_canary`.

## S3 sovereignty forced/recovery drill

Note: `BRAIN_SQLITE_FORCE_FALLBACK=1` affects the process where brain-autorecall runs. For forced-row capture, local mode was used for the drill turn.

Forced + recovery rows captured with token `freshsovereignty20260227s3local`:

- forced row: `2026-02-27T17:20:57.572Z` -> continuity `json_fallback` reason `forced_drill`, structural `json_fallback` reason `forced_drill`
- recovery row: `2026-02-27T17:23:48.921Z` -> continuity `sqlite_canary`, structural `sqlite_canary`

Validation command:

- `python brain/tools/sqlite_sovereignty_drill.py --workspace "C:\OpenClaw Brain FastLane\workspace" --surface both --prompt-token "freshsovereignty20260227s3local" --max-gap-rows 20`

Result: PASS.

## S4 final readiness pack

All PASS:

- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`
- `python brain/tools/sqlite_structural_matrix.py --workspace "C:\OpenClaw Brain FastLane\workspace"`
- `python brain/tools/sqlite_continuity_matrix.py --workspace "C:\OpenClaw Brain FastLane\workspace"`
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40`
- `python brain/tools/policy_tuner_eval_suite.py --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8`
- `python brain/tools/phase9_promotion_readiness.py --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8`

## Checkpoint state

- `sqlite_rollout_checkpoint.json` set to:
  - `stage: S3`
  - `step: validation`
  - `status: pass`
  - `desiredPercent: 100`
  - note includes stage-probe + sovereignty PASS token.
