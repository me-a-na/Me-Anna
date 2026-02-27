# Session Log Autosave (Fastlane)

## Why

Provide a readable, local autosave layer on top of OpenClaw's native JSONL session transcripts.

Native persistence already exists at:

- `C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\sessions.json`
- `C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\*.jsonl`

## Added in this workspace

### 1) Rollup tool

- Script: `brain/tools/session_rollup.py`
- Function:
  - Reads session index + transcripts
  - Builds a readable markdown rollup from recent user/assistant turns
  - Writes rollup files to:
    - `memory/session-rollups/YYYY-MM-DD/<timestamp>-session-rollup.md`
  - Appends an index line to:
    - `memory/YYYY-MM-DD.md`

Manual run:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\session_rollup.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --agent-id main --max-sessions 12 --max-messages-per-session 10
```

### 2) Cron automation

- Job id: `023cc38b-a509-46eb-af24-81d521aa3913`
- Name: `session-rollup-autosave-fastlane`
- Session target: `isolated`
- Delivery: `none`
- Schedule: every 6 hours (`21600000 ms`)
- Next run controlled by scheduler state.

Job behavior:

1. Executes the rollup command above.
2. Retries once on failure.
3. Appends one JSON line status record to:
   - `brain/_state/body/session-rollup-runlog.jsonl`

## Validation

- Manual run succeeded and produced rollup + daily index entry.
- Forced cron run succeeded (`status=ok`) and wrote runlog entry.

## Notes

- Default rollup excludes `:cron:` and heartbeat sessions to reduce noise.
- Use `--include-cron` if operator wants full machine transcript coverage.
- This layer is additive and does not replace native OpenClaw session JSONL persistence.
