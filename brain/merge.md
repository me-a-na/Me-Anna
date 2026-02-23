# FastLane Integration Runbook (No GitHub Remote)

This runbook defines safe integration from FastLane into Control when working without remote Git safety.

## Operating Model

- **Control lane**: rollout source of truth and promotion evidence.
- **Fast lane**: acceleration lane for implementation and exploratory validation.
- **Rule**: never mix runtime/state artifacts between lanes.
- **Constraint**: keep two-lane topology only (no third gateway/project for this release path).

## Mandatory Backup Order (Before Any Control Modification)

1. **Soak evidence snapshot** (current control evidence)
2. **Full control workspace backup**
3. **Only then** modify control lane

### Completed backup artifacts (this session)

- `C:\OpenClaw Brain\workspace\brain\_backups\control-soak-evidence-20260222-232628.zip`
- `C:\OpenClaw Brain Backups\control-workspace-prechange-20260222-232628.zip`

## Exclusions (Do Not Merge)

Never copy these from FastLane into Control:

- `brain/_state/**`
- `brain/_state/soak/**`
- `brain/_state/runs/**`
- `brain/_state/*.jsonl`
- `brain/_state/brain.db`
- `brain/_state/session-continuity.json`
- `brain/_state/sqlite-shadow-parity.json`
- `brain/_state/error-events.jsonl`
- `brain/_state/error-signatures.json`
- `brain/_state/error-policy-transitions.jsonl`
- `brain/_state/reports/**`
- `brain/_backups/**`
- `*.db`
- `*.jsonl`
- `*.log`
- `*_latest.json`
- `tmp*`
- `tmp-bin/**`
- `NUL`
- launcher stdout/stderr files under soak folders
- machine-local config files outside workspace (for example `C:\Users\Ceausexu\.openclaw\openclaw.json`)

## Allowed Merge Surface (Default)

Only merge code/docs/tooling slices such as:

- `.openclaw/extensions/brain-autorecall/index.ts`
- `.openclaw/extensions/brain-autorecall/openclaw.plugin.json`
- `brain/nodes/openclaw/brain-autorecall.md`
- `brain/tools/*.py`
- `brain/tools/*.ps1`

Anything else requires explicit review.

## Phase-9 Merge Slicing Rule

Do not mix default-behavior changes with tooling-only additions in one merge step.

- **Slice A (runtime behavior)**:
  - `.openclaw/extensions/brain-autorecall/index.ts`
  - `.openclaw/extensions/brain-autorecall/openclaw.plugin.json`
  - `brain/nodes/openclaw/brain-autorecall.md`
- **Slice B (tooling/read-only checks)**:
  - `brain/tools/policy_tuner_eval_suite.py`
  - `brain/tools/phase9_promotion_readiness.py`
  - `brain/tools/sqlite_integrity_check.py`
  - `brain/tools/sqlite_sovereignty_drill.py`
  - `brain/tools/control_post_soak_closeout.py`
  - `brain/tools/backup_control_premerge.ps1`
  - `brain/tools/continuity_stage_gate_report.py`

Apply Slice A first, verify gates, then apply Slice B.

## Post-Soak Fast Path Commands

Use these after control 24h soak reaches `state=completed`.

1) Final active gate snapshot

```powershell
python "C:\OpenClaw Brain\workspace\brain\tools\continuity_stage_gate_report.py" --workspace "C:\OpenClaw Brain\workspace" --stage active
```

2) Fresh sovereignty drill (forced -> normal)

Use a unique token in both prompts (example: `postsoak-20260224-a`).

```powershell
cmd.exe /d /s /c "set BRAIN_SQLITE_FORCE_FALLBACK=1&& openclaw.cmd agent --local --session-id sovereignty-forced-postsoak-a --message \"sqlite sovereignty drill postsoak-20260224-a: reply only ok and use no tools\" --timeout 8 --json"

openclaw.cmd agent --local --session-id sovereignty-normal-postsoak-a --message "sqlite sovereignty drill postsoak-20260224-a: reply only ok and use no tools" --timeout 8 --json

python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_sovereignty_drill.py" --workspace "C:\OpenClaw Brain\workspace" --surface both --prompt-token "postsoak-20260224-a" --max-gap-rows 20
```

3) Integrity/WAL sanity

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_integrity_check.py" --workspace "C:\OpenClaw Brain\workspace" --include-counts
```

4) One-command closeout check pack (optional wrapper)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\control_post_soak_closeout.py" --control-workspace "C:\OpenClaw Brain\workspace" --tools-workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --prompt-token "postsoak-20260224-a" --write-report
```

5) Backup order before control merge

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\backup_control_premerge.ps1" -WorkspaceRoot "C:\OpenClaw Brain\workspace" -FullBackupRoot "C:\OpenClaw Brain Backups"
```

## Plan A: Code-Only Merge (Preferred when Control Gate Passed)

1. Freeze manual traffic on Control lane.
2. Re-check latest control backups exist.
3. Build candidate file list from FastLane changes.
4. Filter candidate list through the exclusion list.
5. Copy only allowed code files to Control.
6. Run control validation checks:
   - continuity gate report for current stage
   - SQLite integrity/journal check
   - forced fallback drill check
   - persisted failure coverage gap check
7. If validation passes, continue staged rollout.

## Plan B: No-Merge Cutover (When FastLane Reaches Final Green)

Use this when FastLane completes full implementation and passes final integrated long soak.

1. Freeze Control lane and keep it intact.
2. Take a fresh full backup of both Control and FastLane roots.
3. Stop active gateway task.
4. Switch active service/workspace to FastLane root.
5. Start gateway and run smoke checks.
6. Run a short post-cutover confirmation soak.
7. Keep old Control folder as rollback target until next signoff window.

## Rollback

- If merge/cutover validation fails, stop and revert immediately using the latest full backup.
- Do not attempt partial state merges.
- Resume from last known green control snapshot.

## Minimal Verification Checklist

- Stage gate status is `PASS` for required thresholds.
- `continuitySqliteShadowOverlap` remains at/above threshold.
- `continuitySqliteShadowRunCountDrift` within threshold.
- `continuitySqliteShadowMissingCriticalCount` within threshold.
- `PRAGMA integrity_check` and `PRAGMA quick_check` return `ok`.
- `PRAGMA journal_mode` matches expected mode (`wal`).
- Forced fallback drill records `forced_drill` fallback reason.
- A normal run immediately after forced drill returns to SQLite read mode.
- `errorToolResultPersistedFailureCoverageGap` remains `0`.
