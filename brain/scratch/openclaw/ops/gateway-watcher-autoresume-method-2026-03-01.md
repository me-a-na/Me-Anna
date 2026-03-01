---
id: openclaw/ops/gateway-watcher-autoresume-method-2026-03-01
title: Fastlane watcher-backed gateway restart + auto-resume ping method
kind: Scratch
status: active
scope: project
tags: [openclaw, gateway, restart, watcher, resume, autonomy]
created_at: 2026-03-01T21:36:30Z
updated_at: 2026-03-01T21:36:30Z
confidence: 0.94
sources: [user, tool-output, code]
promote_hint: true
---

## Operator intent

Adopt a deterministic restart method for fastlane:
- watcher owns relaunch in a visible window
- restart cutover kills only old gateway process tree
- post-restart continuation ping tells agent to resume interrupted task
- avoid multi-window launch storms

## Implemented assets

- `brain/tools/gateway-port-guardian.ps1`
  - monitors port 18790
  - launches one visible gateway window when port becomes free and no matching process exists
  - anti-spam controls: single-instance mutex + cooldown + launcher alive check
  - startup install supports Scheduled Task, falls back to Startup folder `.cmd` when task registration denied

- `brain/tools/gateway-restart-autoresume.ps1`
  - ensures guardian is running
  - captures old gateway process roots and kills old tree
  - waits for health (`openclaw status --json` reachable)
  - sends resume ping via `openclaw system event --mode now|next-heartbeat`
  - writes lifecycle artifact: `brain/_state/lifecycle/gateway-restart-autoresume-last.json`

- `brain/tools/gateway-handoff-visible.ps1`
  - visible window handoff helper retained for manual cutover path

## Docs/instructions updated

- `docs/OPERATIONS_A_TO_Z.md`
- `docs/GATEWAY_SELF_RESTART_HANDOFF.md`
- `AGENTS.md` (restart autonomy rule)

## Validation evidence

- Guardian status confirms startup fallback + runtime alive checks:
  - mode: `startup_folder`
  - `startupCmdExists: true`
  - `launcherAlive: true`
- Auto-resume script dry-run confirms process targeting and resume payload rendering.

## Usage

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "apply runtime change" -ResumeText "Reminder: gateway restart complete; resume the pending task."
```
