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
  - Builds readable markdown rollups from recent `user/assistant` turns (ignores tool-result chatter)
  - Writes rollup files to:
    - `memory/session-rollups/YYYY-MM-DD/<timestamp>-session-rollup.md`
  - Appends index lines to:
    - `memory/YYYY-MM-DD.md`

### Trigger behavior (no-spam)

The tool now supports trigger state and can no-op safely.

Default trigger mode in cron is:

- `--trigger-mode assistant`

Meaning:

- save only when a **new assistant final reply** appears since last saved state,
- skip saves when conversation is idle,
- avoids periodic spam while sleeping/no chat.

Optional char trigger is also supported:

- `--trigger-mode chars --min-new-chars 100000`
- or `--trigger-mode either` for OR behavior.

Manual run (force save):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\session_rollup.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --agent-id main --max-sessions 12 --max-messages-per-session 10 --trigger-mode assistant --min-new-chars 100000 --state-file "C:\OpenClaw Brain FastLane\workspace\brain\_state\body\session-rollup-state.json" --force
```

### 2) Cron automation

- Job id: `023cc38b-a509-46eb-af24-81d521aa3913`
- Name: `session-rollup-autosave-fastlane`
- Session target: `isolated`
- Delivery: `none`
- Schedule: every 5 minutes (`300000 ms`)
- Effective behavior: every 5 minutes **check**, save only when trigger condition is met.

Job behavior:

1. Executes `session_rollup.py` with assistant-trigger mode.
2. If `saved=false`, treat as successful no-op.
3. Retries once on command failure.
4. Appends one JSON line status record to:
   - `brain/_state/body/session-rollup-runlog.jsonl`

## Validation

- Manual forced save succeeded.
- Immediate rerun without new reply returned `saved=false` no-op.
- Forced cron run succeeded and recorded no-op runlog correctly.

## Notes

- Default rollup excludes `:cron:` and heartbeat sessions to reduce noise.
- Use `--include-cron` if full machine transcript coverage is desired.
- This layer is additive and does not replace native OpenClaw session JSONL persistence.
