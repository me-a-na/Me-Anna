---
name: gateway-restart-autoresume
description: "Watcher-backed OpenClaw gateway restart and auto-resume flow on Windows fastlane. Use when a task requires restarting the gateway while keeping recovery deterministic: verify guardian watcher, cut over old gateway safely, wait for health, then trigger deterministic main-session resume."
---

# Gateway Restart Autoresume (Fastlane)

Use this skill to perform restart cutovers without losing continuity.

## Core procedure

1. Verify guardian status:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -Status
```

2. If guardian is missing, install/start it:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1" -InstallStartup -StartTaskNow
```

3. Preview process targeting first when uncertain:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "preview" -DryRun
```

4. Execute restart + deterministic resume request + resume-turn observation:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-restart-autoresume.ps1" -Reason "apply runtime change" -ResumeText "Gateway restart complete. Continue the interrupted task."
```

   v3 behavior:
   - writes `brain/_state/lifecycle/gateway-resume-request.json` **before** cutover.
   - appends a short resume-context recap (latest user/assistant preview) to `ResumeText` by default; disable with `-DisableResumeContextRecap`.
   - sets post-restart thinking level to `xhigh` by default via `/t xhigh`; override with `-PostRestartThinkingLevel <level>` or disable with `-DisablePostRestartThinkingLevel`.
   - guardian dispatches the request after gateway health is back via `openclaw agent --session-id <main-session-id> --message <ResumeText>` and also honors `forceThinkingLevel` in the pending request.
   - resume observation filters out pure thinking-level acknowledgements (e.g., `/t xhigh` ack text) so they do not count as successful resume turns.
   - failed guardian dispatches are only auto-cleared as "already observed" when there is delivery evidence and the observed assistant turn is newer than the dispatch-attempt floor.
   - if the in-band script survives, it still attempts system-event + local fallback observation and clears pending request when already observed.

5. Verify post-restart health + resume observation artifact:

```powershell
openclaw status
Get-Content "C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle\gateway-restart-autoresume-last.json" -Raw
```

## Optional: set global default thinking level (`xhigh`)

For new sessions, set config default:

```powershell
openclaw --profile fastlane gateway config.patch --json '{"agents":{"defaults":{"thinkingDefault":"xhigh"}}}'
```

Notes:
- `config.patch` triggers a gateway restart.
- Existing sessions may still require explicit `/t xhigh` after restart (handled automatically by this restart flow unless disabled).

## Safety rules

- Get explicit user go-ahead before restart timing.
- Never kill arbitrary `node.exe`; target only the matching fastlane gateway tree.
- Keep visible launcher ownership with guardian watcher (avoid multi-window spam).
- If health does not recover before timeout, report BLOCKED with exact failure and next action.
- If restart passes but no new assistant text turn is observed (including fallback path), treat as DEGRADED and surface explicit remediation.

## Manual fallback

If needed, run visible handoff helper:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-handoff-visible.ps1"
```
