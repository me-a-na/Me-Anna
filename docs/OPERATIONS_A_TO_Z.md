# Operations A to Z - ME-ANNA Fastlane

This is the disaster-recovery and full-operation runbook for the upgraded dual-lane system.

If local machines are wiped and only repos remain, this file is the restoration contract.

## 1) System Model

- ME-ANNA (`me-anna`) = fastlane execution and convergence lane.
- ADAMU (`jarvis`) = control rollback anchor.
- Both lanes share integration architecture but keep runtime state isolated.
- This is not the old JSON-only prototype path.

## 2) Mandatory Isolation

- Never copy runtime state between lanes.
- Never merge `brain/_state/*`, `brain/_backups/*`, `*.db`, `*.jsonl`, `*.log`.
- Keep lane roots and ports distinct.

## 3) Prerequisites

Install:
- Git
- Node.js 20+
- Python 3.11+
- OpenClaw CLI (`openclaw.cmd` in PATH)
- PowerShell

Verify:

```powershell
git --version
node --version
python --version
openclaw.cmd --version
```

## 4) Clone and Checkout

```powershell
git clone git@github.com:ceausexu/Me-Anna.git "C:\OpenClaw Brain FastLane\workspace"
git -C "C:\OpenClaw Brain FastLane\workspace" checkout me-anna

git clone git@github.com:ceausexu/Adamu.git "C:\OpenClaw Brain\workspace"
git -C "C:\OpenClaw Brain\workspace" checkout jarvis
```

## 5) Enable Plugin

```powershell
openclaw.cmd --profile fastlane plugins enable brain-autorecall
openclaw.cmd plugins enable brain-autorecall
```

### 5b) Optional outbound Telegram mirror (brain-autorecall)

`brain-autorecall` can mirror outbound assistant messages to a fixed Telegram target with loop/dedupe guards.

Config keys (`plugins.entries.brain-autorecall.config.*`):
- `telegramMirrorEnabled` (bool, kill-switch)
- `telegramMirrorTo` (target chat/user id, e.g. `685428367`)
- `telegramMirrorAccountId` (optional account id)
- `telegramMirrorDedupeSeconds` (duplicate suppression window)

Example patch payload fragment:

```json
{
  "plugins": {
    "entries": {
      "brain-autorecall": {
        "config": {
          "telegramMirrorEnabled": true,
          "telegramMirrorTo": "685428367",
          "telegramMirrorDedupeSeconds": 30
        }
      }
    }
  }
}
```

Disable fast (kill-switch): set `telegramMirrorEnabled=false` and restart gateway.

### 5c) Tool-result transcript flood guard (brain-autorecall)

`brain-autorecall` now quarantines oversized `tool_result` payloads before transcript persistence.

Config keys (`plugins.entries.brain-autorecall.config.*`):
- `toolResultQuarantineEnabled` (bool, default `true`)
- `toolResultQuarantineMaxChars` (int, default `12000`)
- `toolResultQuarantinePreviewChars` (int, default `480`)

Behavior:
- If serialized `tool_result` exceeds `toolResultQuarantineMaxChars`, full payload is written to `brain/_state/tool-results/<date>/<session>/...json`.
- Transcript keeps only a compact `tool_result_quarantined` stub with artifact path/hash + short preview.
- Broad list/history calls are auto-bounded before execution (`sessions_list.limit<=20` and forced `messageLimit=0`; `sessions_history.limit<=80`; `cron runs limit<=40`) to reduce same-turn context floods.

## 6) Gateway Bring-Up

Fastlane:

```powershell
openclaw.cmd --profile fastlane gateway run --port 18790 --bind loopback
```

Control:

```powershell
openclaw.cmd gateway run --port 18789 --bind loopback
```

Health:

```powershell
openclaw.cmd --profile fastlane status --json
openclaw.cmd status --json
```

### Gateway restart handoff (agent intent + external executor)

When config is persisted but runtime restart is required, use handoff instead of in-band self-termination.

1) Agent/request writer (safe inside session):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\request_gateway_restart.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --port 18790 --bind loopback --reason "apply runtime config"
```

2) External executor (separate shell/session):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\process_gateway_restart_request.ps1" -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Profile fastlane
```

3) Optional checkpoint update around restarts:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_rollout_checkpoint.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --action set --stage S1 --step pre-restart --status waiting_restart --desired-percent 10
```

Detailed notes: `docs/GATEWAY_SELF_RESTART_HANDOFF.md`.

### Gateway port guardian (auto relaunch + startup)

Use when you want fastlane gateway to auto-recover if port `18790` becomes free.

Install at startup and start now:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -InstallStartup -StartTaskNow
```

Status:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -Status
```

Remove startup registration:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -RemoveStartup
```

Behavior guards:
- launches **one visible** gateway window only when no matching process exists and port is free
- retry loop runs in that same visible window (no multi-window spam)
- launch cooldown gate prevents rapid respawn storms
- startup registration prefers Scheduled Task and falls back to Startup folder `.cmd` when task creation is denied

### Autonomous restart + resume ping (ME-ANNA default)

Use this when a task requires restart and you want automatic post-restart continuation nudge.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "apply runtime change" -ResumeText "Gateway restart complete. Continue the interrupted task."
```

What it does:
- verifies/starts guardian watcher first
- writes pending deterministic resume request file: `brain/_state/lifecycle/gateway-resume-request.json`
- appends a short context recap (latest user/assistant preview) to resume text by default (`-DisableResumeContextRecap` to disable)
- sets thinking level to `xhigh` after restart by default (`/t xhigh`; override with `-PostRestartThinkingLevel <level>` or `-DisablePostRestartThinkingLevel`)
- kills existing fastlane gateway process tree (`--profile fastlane --port 18790 --bind loopback`)
- guardian waits for healthy gateway and dispatches resume to main session via `openclaw agent --session-id <main-session-id> --message <resume>`
- guardian retry policy is bounded (default max 3 attempts, delay 10s, clamped) and auto-clears pending requests if a meaningful assistant turn is already observed (anti-spam)
- in-band script still attempts `openclaw system event --mode now` + observation when it survives cutover
- writes artifacts: `brain/_state/lifecycle/gateway-restart-autoresume-last.json` and `brain/_state/lifecycle/gateway-resume-dispatch-last.json`

Dry-run preview:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "preview" -DryRun
```

Set global default thinking level to `xhigh` (new sessions):

```powershell
openclaw --profile fastlane gateway config.patch --json '{"agents":{"defaults":{"thinkingDefault":"xhigh"}}}'
```

(`config.patch` restarts the gateway.)

## 7) Soak Operations

Fastlane soak:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\start_sqlite_soak.ps1" -DurationHours 24 -CadenceSeconds 120 -ProcessTimeoutSeconds 45 -Workspace "C:\OpenClaw Brain FastLane\workspace" -OpenclawCmd "openclaw.cmd" -Profile fastlane
```

Control soak:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain\workspace\brain\tools\start_sqlite_soak.ps1" -DurationHours 24 -CadenceSeconds 120 -ProcessTimeoutSeconds 35 -Workspace "C:\OpenClaw Brain\workspace" -OpenclawCmd "openclaw.cmd"
```

Status files:
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\soak\sqlite-soak-latest.json`
- `C:\OpenClaw Brain\workspace\brain\_state\soak\sqlite-soak-latest.json`

Stale-status reconciliation (fastlane body):
- If soak status is stuck at `state=running` with dead PID, run:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --dry-run
```

- This reconciles status to `aborted` (`reconciledReason=stale_running_pid_dead`) and emits strong signal `soak_process_died` for wake/escalation.
- Output keeps canonical UTC timestamps (`...Z`) and now also includes local companion fields (`...Local`) using `Europe/Bucharest` by default (override with `BODY_OUTPUT_TIMEZONE`).

Temporary suspension (animation implementation window):
- Abort any running soak process and set latest status to `aborted`.
- Pause scheduler row:

```powershell
python -c "import sqlite3; db=r'C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db'; conn=sqlite3.connect(db, timeout=10); cur=conn.cursor(); cur.execute(\"UPDATE future_plans SET status='paused' WHERE plan_id='soak_window'\"); conn.commit(); conn.close()"
```

- Keep `soak_window` paused until explicit final integrated soak is requested.

## 8) Abnormal Stop Definition (Strict)

Block declaration and switch to remediation if any condition is true in the declaration lane window:

- soak status `state != completed`
- soak `timeoutCount > 0`
- soak `nonZeroExitCount > 0`
- fallback reason observed outside explicit forced-drill validation
  - exception A: continuity `low_overlap` with both `jsonLineCount=0` and `sqliteLineCount=0` (empty-context compare) is tracked as benign and does not count as actionable non-forced fallback breach
  - exception B: continuity fallback containing `high_run_count_drift` is tracked as benign when parity remains near-identical (`missingCritical=0`, `jsonLineCount==sqliteLineCount>0`, reason tokens subset of `{low_overlap,high_run_count_drift}`, and either `runCountDrift<=1` with `overlap>=0.8` or `runCountDrift<=2` with perfect `overlap=1.0`)
  - exception C: when `sqliteStateMirrorJsonWrites=false` (post-burn-in mirror-off mode), parity-only fallback reasons (`low_overlap`, `high_run_count_drift`, `missing_critical_lines`) are tracked as benign if `jsonLineCount==sqliteLineCount>0`; these reflect expected JSON-vs-SQLite divergence under SQLite authority without JSON mirror writes.
  - exception D: cognitive passive-stream cron cold-session drift (`reason={low_overlap,high_run_count_drift}`, mirror writes disabled, `jsonLineCount=0`, `sqliteLineCount>0`, `missingCritical=0`, cron session + cognitive prompt) is tracked as benign seeded drift and does not count as actionable non-forced fallback.
- continuity metric breach (`overlap`, `run drift`, `missing critical`, persisted coverage gap)
  - note: overlap/drift/missing quality checks are evaluated on compared canary rows (`comparedCanaryCount>0`); when the window has only fallback rows, fallback classification/threshold drives PASS/FAIL and overlap metrics are reported as `null`.

## 9) Strict Closeout Gate Pack

All checks must PASS.

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_integrity_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\policy_tuner_eval_suite.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\phase9_promotion_readiness.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_sovereignty_drill.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --surface both --prompt-token "postsoak-token-a" --max-gap-rows 20
```

Policy:
- Any FAIL = no declaration.
- Any FAIL must be reported as **BLOCKED/FAILING** (explicit, first-line status).
- For each FAIL, include exact failing gate, concrete remediation command/path, and next validation step.
- Fix smallest failing slice, rerun failed gate, then rerun full pack.
- No downplayed language while a gate remains unresolved.

## 10) Evidence Freeze

Archive:
- soak logs
- reports
- DB snapshot
- backup artifacts

Declaration artifact must include:
- git commit hash
- DB schema/version snapshot
- config knob snapshot
- gate outputs and timestamps
- rollback target

## 11) Animation Phase Entry Rules

Start only after strict closeout PASS.

Hard constraints:
- read-only plus plan-writing only in v1
- one plan execution per tick
- bounded plans per hour/day
- exponential backoff on repeated no-signal loops
- explicit rate-limit backoff state (`rate_limited` signal, streak+retry timestamps, soak-window deferral)
- API-budget autopause gate: recent quota/rate-limit signatures from `brain/_state/error-events.jsonl` defer non-allowlisted plans until `nextRetryAt`, then auto-resume when retry window expires (allowlisted continuity plans continue, including `internal_voice_tick`)
- always-alive reseed path when queue empties (`heartbeat_check` + `internal_voice_tick`)
- headvoice mailbox advisory lane (M1) runs inside `internal_voice_tick` and writes to `brain/_state/body/headvoice/*` (protocol: `docs/HEADVOICE_DFN_PROTOCOL.md`; follow-up query helper: `brain/tools/headvoice_query_append.py`); internal voice is PLAN-only with execute-request clamp/audit (`internal_voice_thread.jsonl`, `policy_audit.jsonl`)
- script-only headvoice router is available via `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_direct_router.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --main-profile fastlane --backvoice-profile fastlane-backvoice --main-agent main --backvoice-agent backvoice --policy-path "C:\OpenClaw Brain FastLane\workspace\brain\config\headvoice_backvoice_policy.json" --session-id dreamer-headvoice` (tick -> direct-send -> finalize; no cron `agentTurn` required; deny-first policy preflight + auth-split + tool-contract gate enforced)
- direct urgent advice path is available via `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_direct_query.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --main-profile fastlane --backvoice-profile fastlane-backvoice --main-agent main --backvoice-agent backvoice --policy-path "C:\OpenClaw Brain FastLane\workspace\brain\config\headvoice_backvoice_policy.json" --session-id dreamer-headvoice --question "<main question>"` (appends priority=`now` query and immediately runs router)
- backvoice deny-first policy currently allowlists read-only research tools including `web_search`, `web_fetch`, and `browser` (browser use is restricted to research/navigation/snapshot intent; write/exec/automation/messaging tools remain denied)
- Windows task runner install/status for script-only wake loop: `powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-script-waker.ps1" -Install -CadenceMinutes 5 -Profile fastlane -BackvoiceProfile fastlane-backvoice` (status: `-Status`, run now: `-RunNow`). Router hardening now runs child commands with no-window flags and resolves `openclaw.cmd` to `node ...\openclaw.mjs` when available to avoid `.cmd` argument/console issues. If 5-minute popup behavior appears, keep the task disabled and use one-shot `-RunNow` until explicitly re-enabled.
- deterministic headvoice mailbox selftest is available via `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"`
- deterministic body execute-authority selftest is available via `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_execute_authority_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"`
- deterministic backvoice tool-contract selftest is available via `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_tool_contract_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"`
- immutable safety floors

Context separation:
- body/scheduler context is injected only into body tasks
- normal interactive sessions query body state on demand
- body state must not pollute normal coding sessions

Plan verifier requirements:
- allowlisted plan kinds (`heartbeat_check`, `integrity_check`, `gate_snapshot`, `internal_voice_tick`, `soak_window`, `post_soak_digest`, `curiosity_experiment`, `adopt_mutation`)
- frequency caps
- required evidence IDs for adoption-level changes
- `adopt_mutation` hard execute-authority gate (`surface=main`, `mode=execute`, `operatorAuthorized=true`) with deny audit log at `brain/_state/body/mutation-authority-audit.jsonl`
- execute-mode UX contract is explicit in result payload (`modeIndicator`) and auto-returns to PLAN after the single bounded execute step
- mutation queue persist only after proof verifier gate (rollback handle + linked evidence refs + hashed evidence)
- plan-update self-mod writes pass verifier envelope (allowlisted plan IDs + bounded recurrence/status/priority + soak pause lock)
- forbidden actions list enforced

## 12) Process Hygiene

- Never terminate active soak parent, gateway, or server by cleanup automation.
- Reap stale child agent hangs only after command-line verification.

## 13) Recovery Checklist

1. Install prerequisites.
2. Clone repos and checkout lane branches.
3. Enable plugin in each lane.
4. Start gateways on separate ports.
5. Run status checks.
6. Resume soak and gate workflow.
7. Rebuild runtime state naturally through operation.

## 14) Canonical Documentation

- `AGENTS.md`
- `SOUL.md`
- `TASKLIST.md`
- `brain/merge.md`
- `docs/ME_ANNA_WINDOWS_A2Z_MIGRATION_AND_STARTUP.md` (exact-state transfer + startup runbook)

Keep these updated whenever commands, thresholds, ports, or policy change.

## 15) Gated Learning A->Z (Continuous)

Core A->Z pipeline command:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_pipeline.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --reason "manual-a2z"
```

Done-done extended pipeline command:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_done_done_pipeline.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --activate-router-if-pass --reason "manual-done-done"
```

Router evaluation + mode activation:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_router_shadow_eval.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_route_mode_set.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --mode active --reason "manual-activate" --require-pass-for-active
```

Done-done readiness report:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_done_done_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Evidence/report outputs:
- `brain/_state/learning/**`
- `brain/_state/reports/learning-*.json`
- `brain/scratch/openclaw/learning/learning-pipeline-run-YYYY-MM-DD.md`
- `brain/scratch/openclaw/learning/learning-done-done-pipeline-YYYY-MM-DD.md`

Rollback command:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_rollback.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --rollback-to baseline-control --reason "manual-rollback"
```

Scheduled automation:
- Cron job `26150716-09ee-4528-af29-c57512430b74` (`learning-a2z-gated-pipeline`, every 6h, isolated, delivery none)
- Cron payload executes `learning_done_done_pipeline.py`.
- Runlog: `brain/_state/body/learning-a2z-runlog.jsonl`

## 16) FULL_BRAIN restore snapshots

Snapshot (safe, secrets excluded):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_snapshot.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --out-root "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots" --label "safe"
```

Restore dry-run:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>"
```

Restore apply:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>" --apply
```

Notes:
- Use `--include-secrets` and `--restore-secrets` only for local offline replay; avoid committing secrets.
- Out-root must be outside copied runtime paths (guarded in tool).

## 17) Context Drift Auto-Lite (low-noise)

Purpose:
- detect hard context-integrity drift automatically
- avoid soft false-positive spam during legitimate high-context tasks

Checker command (detect only):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Checker command (safe deterministic auto-fix for missing/empty required anchors):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --autofix-missing-required
```

Artifacts:
- state: `brain/_state/body/context-drift-state.json`
- runlog: `brain/_state/body/context-drift-runlog.jsonl`

Behavior summary:
- hard drift alert only (missing required anchors, sustained critical context pressure, repeated status unavailability)
- optional `--autofix-missing-required` restores missing/empty required anchors from git HEAD when tracked (deterministic scope only)
- pressure-mode latch auto-on/off based on deterministic thresholds (no semantic "heavy task" classifier)
- critical pressure requires confirmation sample before alerting

Safe explicit trigger test (non-destructive):

```powershell
# 1) create isolated empty workspace for synthetic drift
New-Item -ItemType Directory -Path "C:\OpenClaw Brain FastLane\workspace\_tmp\context-drift-test" -Force | Out-Null

# 2) run checker against the empty workspace (expected DRIFT)
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace\_tmp\context-drift-test"

# 3) run normal workspace check (expected OK)
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Test-note convention:
- write a scratch note under `brain/scratch/openclaw/ops/` titled with `context-drift-*-test-*` and include command + observed status.
