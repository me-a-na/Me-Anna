# ME-ANNA Host Bootstrap Manifest

Date: 2026-03-15
Status: prepared

## Why This Exists

Canonical ME-ANNA restore already covers the workspace plus the fastlane state directories. The remaining host gap is the machine runtime around it, including whichever OpenClaw runtime fastlane is currently using.

That missing host layer includes:

- Node at `C:\Program Files\nodejs\node.exe`
- Python crypto package `pyrage` for exact recovery bundle encryption/decryption
- optional `cloudflared` at `C:\Program Files (x86)\cloudflared\cloudflared.exe`
- the Windows scheduled tasks that relaunch the gateway and hard-save guardian

## Current Truth

- The live fastlane gateway is currently launched by [gateway.cmd](C:/Users/Ceausexu/.openclaw-fastlane/gateway.cmd).
- That launcher now resolves through [openclaw-fastlane-cli.ps1](C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/openclaw-fastlane-cli.ps1).
- The shared fastlane wrapper now selects the workspace runtime only if it supports the configured primary model.
- Because the current workspace runtime is missing `openai-codex/gpt-5.4`, live fastlane currently falls back to the global npm OpenClaw install.
- The live global install now also depends on a repo-owned runtime patch for the Windows `EPERM` device-state rename seam:
  - registry: [openclaw_runtime_patch_registry.json](C:/OpenClaw%20Brain%20FastLane/workspace/brain/config/openclaw_runtime_patch_registry.json)
  - tool: [manage_openclaw_runtime_patch.ps1](C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/manage_openclaw_runtime_patch.ps1)

## Recommended Direction

- Short-term: keep the current global runtime explicit as the live path while preserving the staged workspace runtime for later parity repair.
- Longer-term: move back to the workspace-pinned runtime once it matches the known-good model catalog.

That means the answer to "should it be global or workspace?" is:

- Current live reality: global runtime, with a staged workspace runtime candidate
- Better recovery posture: workspace-pinned once parity is restored

## Fastlane-Critical Host Dependencies

1. Node runtime
   - path: `C:\Program Files\nodejs\node.exe`
   - observed version: `v24.13.1`
   - role: runs the gateway entrypoint

2. Global OpenClaw runtime
  - path: `C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw`
  - observed version: `2026.3.23-2`
  - role: provides the current live runtime used by the fastlane wrapper and gateway launcher

3. Global runtime patch state
  - patch id: `openclaw_windows_atomic_write_eperm_retry_v1`
  - role: keeps the live global runtime tolerant of Windows `EPERM` rename contention on `pending.json` / `paired.json`
  - verify or reapply with:
    - `powershell -NoProfile -ExecutionPolicy Bypass -File brain\\tools\\manage_openclaw_runtime_patch.ps1 -WorkspaceRoot \"C:\\OpenClaw Brain FastLane\\workspace\"`
    - add `-Apply` to reapply idempotently

4. Fastlane state directory
  - path: `C:\Users\Ceausexu\.openclaw-fastlane`
  - role: config, launcher, token, local gateway state

5. Workspace repo
  - path: `C:\OpenClaw Brain FastLane\workspace`
  - role: ME-ANNA tools, lifecycle state, docs, restore/export logic

6. Exact recovery crypto dependency
  - package: `pyrage==1.3.0`
  - runtime: `C:\Python313\python.exe`
  - role: age-passphrase encryption/decryption for encrypted exact-recovery bundles

## Optional / Scope-Limited Dependencies

- `cloudflared`
  - path: `C:\Program Files (x86)\cloudflared\cloudflared.exe`
  - observed version: `2025.8.1`
  - needed only for tunnel exposure, not for local OpenClaw main-path testing

- workspace-pinned OpenClaw runtime candidate
  - path: `C:\OpenClaw Brain FastLane\workspace\vendor\openclaw-runtime\node_modules\openclaw`
  - current role: staged candidate only until model parity is repaired

- `git`
  - path: `C:\Program Files\Git\cmd\git.exe`
  - used for repo operations and maintenance

- `python`
  - path: `C:\Python313\python.exe`
  - used by restore/export and controller utilities

## Fastlane Task Set

Required:

- `OpenClaw Gateway (fastlane)`
  - execute: `C:\Users\Ceausexu\.openclaw-fastlane\gateway.cmd`

- `OpenClaw Hard Save Rotation (fastlane)`
  - execute: `powershell.exe`
  - arguments: `-NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\backup-archive-guardian.ps1" -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace"`

Optional / situational:

- `OpenClaw Headvoice Script Waker (fastlane)`
  - currently disabled

- `OpenClaw Gateway`
  - sibling default-profile gateway, not required for ME-ANNA fastlane itself

## Bootstrap Sequence After a Host Loss

1. Restore the workspace and fastlane state using the canonical full-brain restore path.
2. Reinstall or restore Node.
3. Reinstall or restore the current live global OpenClaw runtime.
4. Reapply the repo-owned OpenClaw runtime patch so the Windows `EPERM` atomic-write fix is present on the live global install again.
5. If `workspace\vendor\openclaw-runtime\node_modules` is missing, run the host bootstrap script to restore the staged local runtime.
6. Reinstall `cloudflared` only if external tunnel exposure is needed.
7. Verify [gateway.cmd](C:/Users/Ceausexu/.openclaw-fastlane/gateway.cmd) still points at [openclaw-fastlane-cli.ps1](C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/openclaw-fastlane-cli.ps1).
8. Recreate or verify the fastlane scheduled tasks.
9. Start the gateway and hard-save guardian.
10. Verify:
   - `status = PASS`
   - `recover = PASS`
   - `decisionSameness = matched`
   - `closureLoop = ready`
   - runtime patch status reports `patched = true`

## Canonical Machine-Readable Source

The machine-readable version of this manifest lives at [me_anna_host_bootstrap_manifest.json](C:/OpenClaw%20Brain%20FastLane/workspace/brain/config/me_anna_host_bootstrap_manifest.json).

The bootstrap/repair script that consumes it lives at [bootstrap_fastlane_host_from_manifest.ps1](C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/bootstrap_fastlane_host_from_manifest.ps1).

Suggested usage:

- dry-run inventory:
  - `powershell -NoProfile -ExecutionPolicy Bypass -File brain\tools\bootstrap_fastlane_host_from_manifest.ps1`
- runtime patch status only:
  - `powershell -NoProfile -ExecutionPolicy Bypass -File brain\tools\manage_openclaw_runtime_patch.ps1 -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace"`
- runtime patch reapply:
  - `powershell -NoProfile -ExecutionPolicy Bypass -File brain\tools\manage_openclaw_runtime_patch.ps1 -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Apply`
- repair tasks only:
  - `powershell -NoProfile -ExecutionPolicy Bypass -File brain\tools\bootstrap_fastlane_host_from_manifest.ps1 -Apply -RepairTasks`
- repair tasks and reinstall the pinned workspace runtime if it is missing:
  - `powershell -NoProfile -ExecutionPolicy Bypass -File brain\tools\bootstrap_fastlane_host_from_manifest.ps1 -Apply -RepairTasks -InstallMissing`
