# Gateway Self-Restart Handoff (Agent Intent + External Executor)

Last updated: 2026-03-02 (Europe/Bucharest)

## Why this exists

The running gateway process should not cut its own power directly in-band.
This pattern splits restart into two parts:

1. **Agent intent** writes a restart request ticket.
2. **External executor** (separate PowerShell/Task Scheduler) performs restart and resumes work.

This keeps restarts short and restart-safe while preserving checkpointed continuation.

## Files

- Request writer (agent-safe):
  - `brain/tools/request_gateway_restart.py`
- Checkpoint helper:
  - `brain/tools/sqlite_rollout_checkpoint.py`
- External executor (run outside active gateway session):
  - `brain/tools/process_gateway_restart_request.ps1`

Lifecycle state path:
- `brain/_state/lifecycle/`
  - `gateway-restart-request.json`
  - `gateway-restart-in-progress.json`
  - `gateway-restart-completed.json`
  - `gateway-restart-failed.json`
  - `sqlite-rollout-checkpoint.json`

## Standard flow

### 1) Write rollout checkpoint (optional but recommended)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_rollout_checkpoint.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --action set --stage S1 --step pre-restart --status waiting_restart --desired-percent 10 --note "apply canary config"
```

### 2) Agent writes restart request

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\request_gateway_restart.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --port 18790 --bind loopback --reason "apply continuity canary percent 10" --resume-command "python C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_rollout_checkpoint.py --workspace C:\OpenClaw Brain FastLane\workspace --action set --stage S1 --step post-restart --status running"
```

### 3) External executor processes request

Run from a separate shell/session (or scheduler):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\process_gateway_restart_request.ps1" -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Profile fastlane
```

If request exists, the executor:
- starts `openclaw.cmd --profile fastlane gateway run --port 18790 --bind loopback --force` in a new process,
- waits for health via `openclaw ... status --json` reachable check,
- runs optional resume command,
- writes completion/failure artifact.

If no request exists, returns `NO_REQUEST`.

### Phase-B authority activation example

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_rollout_checkpoint.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --action set --stage S4 --step phase-b-pre-restart --status waiting_restart --desired-percent 100 --note "activate sqliteStateAuthority=sqlite"
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\request_gateway_restart.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --port 18790 --bind loopback --reason "activate Phase-B sqlite authority mode"
```

Then run the external executor command above and continue with post-restart validation.

## Optional watch mode

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\process_gateway_restart_request.ps1" -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Profile fastlane -Watch -WatchIntervalSeconds 5
```

## Autonomous watchdog cutover + resume ping (preferred for fastlane)

If guardian watcher is enabled, use this restart path for minimal operator friction:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "apply runtime change" -ResumeText "Gateway restart complete. Continue the interrupted task."
```

Behavior:
- ensures guardian watcher is running (`gateway-port-guardian.ps1`)
- writes pending resume request file (`brain/_state/lifecycle/gateway-resume-request.json`) before cutover
- appends a short resume-context recap (latest user/assistant preview) to the resume message by default (`-DisableResumeContextRecap` to opt out)
- sets post-restart thinking to `xhigh` by default (`/t xhigh`) before resume event dispatch (`-PostRestartThinkingLevel <level>` or `-DisablePostRestartThinkingLevel` to override)
- kills current fastlane gateway process tree (watcher relaunches visible gateway window)
- guardian dispatches resume to main session after health recovery via `openclaw agent --session-id <main-session-id> --message <resume>`
  - if request includes `forceThinkingLevel`, guardian sends `/t <level>` first (best effort) before resume message dispatch
  - dispatch is attempted even if session lock file exists (lock presence is logged, not used as a hard blocker)
  - dispatch output is treated as failure when it contains lock/timeout/failover signatures
  - dispatch JSON with `result.meta.aborted=true` is treated as a failed invoke signal, but guardian now checks session output before retrying and clears the request when a meaningful assistant turn already landed
  - default resume dispatch timeout budget is 120s soft / 180s hard-kill to reduce false no-reply on large-context sessions
  - default dispatch policy is bounded retry (default `maxAttempts=3`, clamped to `<=3`, `retryDelaySeconds` clamped to `5..60`) to avoid reminder spam while still recovering from transient lock timeouts
- in-band script still attempts `openclaw system event --mode now` + local observation when it survives the cutover
- local observation counts resume only when the new assistant text is meaningful; the control card (`Current thinking level ...`) is filtered and does not mark PASS
- writes lifecycle artifacts:
  - `brain/_state/lifecycle/gateway-restart-autoresume-last.json`
  - `brain/_state/lifecycle/gateway-resume-dispatch-last.json`

Dry-run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "preview" -DryRun
```

Set `xhigh` as global default for new sessions:

```powershell
openclaw --profile fastlane gateway config.patch --json '{"agents":{"defaults":{"thinkingDefault":"xhigh"}}}'
```

(`config.patch` restarts the gateway.)

## Safety notes

- This design avoids in-band self-termination.
- Request file is explicit audit trail for why restart happened.
- Resume command should be idempotent.
- Keep authority policy aligned with recorded operator decision (JSON-canonical vs Phase-B SQLite authority).
