# ME-ANNA Windows A-to-Z Migration + Startup (Exact-State Oriented)

Use this when moving ME-ANNA fastlane to another Windows PC and you want the same runtime behavior (brain/headvoice/body background engine).

## 0) What "background engine" means in current implementation

Current active background pieces are:

1. **OpenClaw Gateway (fastlane)** service task
2. **Gateway Port Guardian** watcher (startup folder launcher) for port `18790`
3. **Headvoice Script Waker** task exists but is currently **disabled** on this machine
   - reason: recurring 5-minute popup interruption; task left disabled until explicitly re-enabled
   - manual one-shot remains available via `headvoice-script-waker.ps1 -RunNow`
4. **No enabled OpenClaw cron jobs** (as of current state)

## 1) Source-machine preflight (capture exact baseline)

Run on source machine:

```powershell
git -C "C:\OpenClaw Brain FastLane\workspace" rev-parse HEAD
openclaw.cmd --profile fastlane status --json
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -Status
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-script-waker.ps1" -Status
```

## 2) Exact-state export options

### Option A (recommended): FULL_BRAIN snapshot/restore

Create snapshot:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_snapshot.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --out-root "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots" --label "transfer-safe"
```

If you need full local replay including secrets/auth profiles (sensitive):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_snapshot.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --out-root "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots" --label "transfer-full" --include-secrets
```

### Option B: manual copy

Copy workspace + `%USERPROFILE%\.openclaw-fastlane` securely.

## 3) Target machine prerequisites

Install and verify:

```powershell
git --version
node --version
python --version
openclaw.cmd --version
```

## 4) Target machine workspace bootstrap

```powershell
git clone git@github.com:ceausexu/Me-Anna.git "C:\OpenClaw Brain FastLane\workspace"
git -C "C:\OpenClaw Brain FastLane\workspace" checkout me-anna
```

(Optional but recommended) checkout exact source commit from section 1.

## 5) Restore exact runtime state (if using snapshot)

Dry run first:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\<USER>\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>"
```

Apply:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\<USER>\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>" --apply
```

If snapshot includes secrets and you intentionally want to restore them:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\<USER>\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>" --restore-secrets --apply
```

## 6) Start the ME-ANNA engine (background services)

### 6.1 Enable required plugin

```powershell
openclaw.cmd --profile fastlane plugins enable brain-autorecall
```

### 6.2 Start gateway service

```powershell
openclaw.cmd --profile fastlane gateway start
```

### 6.3 Install/start gateway port checker guardian

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -InstallStartup -StartTaskNow
```

### 6.4 Headvoice wake loop options

Use one of these modes:

1) **Persistent window mode (no 5-minute pop/flicker spawn pattern)**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-persistent-window.ps1" -Start -CadenceMinutes 5 -IdleMinutes 60 -CooldownMinutes 60 -Profile fastlane -BackvoiceProfile fastlane-backvoice
```

Status / stop:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-persistent-window.ps1" -Status -Profile fastlane
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-persistent-window.ps1" -Stop -Profile fastlane
```

2) **Scheduled task mode (legacy)**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-script-waker.ps1" -Install -CadenceMinutes 5 -IdleMinutes 60 -CooldownMinutes 60 -Profile fastlane -BackvoiceProfile fastlane-backvoice
```

3) **One-shot only**

```powershell
schtasks /Change /TN "OpenClaw Headvoice Script Waker (fastlane)" /DISABLE
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-script-waker.ps1" -RunNow -Profile fastlane -BackvoiceProfile fastlane-backvoice
```

## 7) Verify health + auth split (new backvoice path)

```powershell
openclaw.cmd --profile fastlane status --json
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -Status
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-script-waker.ps1" -Status
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-persistent-window.ps1" -Status -Profile fastlane
```

Then confirm headvoice router is using auth-split policy by checking latest entries in:

- `brain\_state\body\headvoice\script-router-log.jsonl`

Look for `authSplit.ok=true` plus distinct `mainAuthProfile` and `backvoiceAuthProfile`.

## 8) Optional long-run checks

Soak start:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\start_sqlite_soak.ps1" -DurationHours 24 -CadenceSeconds 120 -ProcessTimeoutSeconds 45 -Workspace "C:\OpenClaw Brain FastLane\workspace" -OpenclawCmd "openclaw.cmd" -Profile fastlane
```

Strict gate pack:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_integrity_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\policy_tuner_eval_suite.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\phase9_promotion_readiness.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8
```

## 9) Rollback/stop controls

```powershell
openclaw.cmd --profile fastlane gateway stop
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -RemoveStartup
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice-script-waker.ps1" -Remove
```

## 10) Additions recommended by backvoice review

- Enforce startup fail-closed checks for auth split (main/backvoice separation)
- Keep explicit status visibility of active auth profiles
- Add secret rotation/revoke runbook (never in git/snapshots/logs unless intentionally encrypted)
- Pin commit/version + export task config for one-command rollback
- Keep boot smoke matrix and UTC/local timestamp mapping in ops logs
