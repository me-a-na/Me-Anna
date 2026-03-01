# M1 dry-run validation pack rerun (2026-03-01)

## Context
User requested fail-closed rerun after fix commit `e04cb01`.

## Evidence artifacts
- `brain/_state/reports/m1-dryrun-2026-03-01/step1.log`
- `brain/_state/reports/m1-dryrun-2026-03-01/step2.log`
- `brain/_state/reports/m1-dryrun-2026-03-01/step3.log`
- `brain/_state/reports/m1-dryrun-2026-03-01/step4.log`

## Executed commands
1. `python brain/tools/run_sqlite_matrix_prompts.py --profile fastlane --stage M1RERUN --timeout 180`
2. `python brain/tools/sqlite_rollout_stage_probe.py --workspace "C:\OpenClaw Brain FastLane\workspace" --expect-continuity-percent 100 --expect-structural-percent 100`
3. `python brain/tools/sqlite_sovereignty_drill.py --workspace "C:\OpenClaw Brain FastLane\workspace" --surface both`
4. `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`

## Exit codes
- Step 1: 0
- Step 2: 0
- Step 3: 0
- Step 4: 0

## Step results
- Step 1: PASS (`count=8`, `failures=0`)
- Step 2: PASS (`status=PASS`)
- Step 3: PASS (`status=PASS`, forced->recovery verified)
- Step 4: PASS (`integrityCheck=ok`, `quickCheck=ok`, `journalMode=wal`)

## Commit refs
- Fix commit used in rerun: `e04cb01` (`Harden sqlite rollout stage probe numeric parsing`)
