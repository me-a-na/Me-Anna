# TOOLS.md - ME-ANNA Local Operators Cheat Sheet

## Canonical Paths

- Fastlane workspace: `C:\OpenClaw Brain FastLane\workspace`
- Control workspace: `C:\OpenClaw Brain\workspace`

## Branch and Remote

- Branch: `me-anna`
- Remote: `git@github.com:ceausexu/Me-Anna.git`

## Gateway

- Fastlane gateway port: `18790`
- Typical start:

```powershell
openclaw.cmd --profile fastlane gateway run --port 18790 --bind loopback
```

## Soak (Fastlane)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\start_sqlite_soak.ps1" -DurationHours 24 -CadenceSeconds 120 -ProcessTimeoutSeconds 45 -Workspace "C:\OpenClaw Brain FastLane\workspace" -OpenclawCmd "openclaw.cmd" -Profile fastlane
```

Status file:
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\soak\sqlite-soak-latest.json`

## Core Validation Commands

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_integrity_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\policy_tuner_eval_suite.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\phase9_promotion_readiness.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8
```

## Safety and Process Hygiene

- Do not terminate soak parent, gateway, or server during normal operation.
- Kill only stale child agent hangs after validating process command lines.
- Keep lane isolation strict; never move runtime state between repos.

## Windows Guardrails

- Use explicit absolute paths in commands.
- Prefer script files for complex PowerShell operations.
- Verify target paths before recursive commands.
- Do **not** run bare PowerShell cmdlets directly in `exec` (example bad: `Get-ChildItem ...`). Wrap with `powershell -NoProfile -ExecutionPolicy Bypass -Command ...`.

## Trace Command Logging (anti-amnesia)

When tracing incidents, log every command with timestamp + exit code to:
- `C:\OpenClaw Brain FastLane\workspace\commands log`

Use:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\cmdlog_runner.py" -- <command tokens>
```

Examples:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\cmdlog_runner.py" -- python --version
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\cmdlog_runner.py" -- powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath 'C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle' -File"
```
