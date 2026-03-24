# Full Brain Restore

`private-state/full-save/` is now the canonical repo-backed latest-state save for ME-ANNA.

## Canonical Path

Canonical export:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\export_private_state.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

Canonical bootstrap / restore:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\bootstrap_me_anna_from_repo.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace" -Apply
```

Exact encrypted bundle export:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\export_exact_recovery_bundle.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

Exact encrypted bundle restore:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\restore_exact_recovery_bundle.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

One-command replacement-machine installer:

```cmd
C:\OpenClaw Brain FastLane\workspace\install_me_anna_exact_recovery.cmd
```

PowerShell form:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\install_exact_recovery_bundle.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

Exact recovery readiness review:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\review_exact_recovery_bundle.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

Dry-run restore only:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\restore_private_state.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

Canonical restore-sameness gate:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\restore_sameness_gate.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

Secondary manual machine-forensic backup:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\create_machine_forensic_backup.ps1" -Workspace "C:\OpenClaw Brain FastLane\workspace"
```

## What The Canonical Save Contains

- `private-state/full-save/.codex`
- `private-state/full-save/.openclaw` when a live legacy profile exists
- `private-state/full-save/.openclaw-fastlane`
- `private-state/full-save/.openclaw-fastlane-backvoice`
- `private-state/full-save/MEMORY.md`
- `private-state/full-save/memory/`
- `private-state/full-save/brain/nodes/`
- `private-state/full-save/brain/scratch/`
- `private-state/full-save/brain/_state/` filtered down to restorable state
- `private-state/full-save/scheduled-tasks/`
- `private-state/full-save/manifest.json`

The manifest records:

- source branch / HEAD
- restore compatibility version
- path bindings for workspace and home rebasing
- live model ids and reasoning defaults
- backvoice mode
- active root and blocked operator-message state
- continuity packet / session identity
- subjective state and re-entry state
- architect mind state plus bounded architect summaries
- approved external source registry
- `worldState`
- `externalConsequenceState`
- `operatorRelationshipState`
- active conversation summary and transcript anchors
- SQLite capture method per database
- scheduled task definitions plus desired enabled/disabled state

## brain/_state Filter

The canonical repo save keeps restorable `brain/_state` artifacts only:

- authoritative DB / SQLite state
- current JSON / JSONL / Markdown runtime state
- controller / continuity / maintenance state that is needed to resume
- blink / wake / posture / healing / lane-health state
- gateway guardian / restart handoff state
- body loop guardian / loop-lock state

It excludes:

- `*.out`
- `*.err`
- `*.log`
- `*.tmp*`
- `*.bak*`
- drill residue under `drills/`
- old timestamped restore snapshots under `restore_snapshots/`

## SQLite Handling

SQLite-backed state is not copied blindly by default anymore.

- Preferred path: SQLite backup API snapshot into the save root
- Fallback path: raw DB copy plus WAL / SHM / journal sidecars when backup fails
- The chosen method is recorded in `manifest.json` for each captured DB

## Push-Safe Snapshot Encoding

The canonical save is now git-host safe as well as restorable.

- compressible stored artifacts that cross the snapshot blob limit are written as `.gz`
- restore does not guess from file extensions alone; it uses `manifest.json` to map stored paths back to their original runtime paths
- this prevents large live DBs such as `.codex/state_5.sqlite` from breaking GitHub pushes while still restoring the original on-disk shape

## Scheduled Tasks

The canonical restore path no longer depends on tasks already existing.

- task XML definitions are exported into `private-state/full-save/scheduled-tasks/`
- restore recreates missing tasks first
- restore then reapplies saved enabled / disabled state
- known repo-owned task helpers are used when that is safer than a raw XML import, for example the headvoice script waker
- repo-owned guardian helpers also cover:
  - gateway port guardian
  - body loop guardian

## Path Rebinding

Restore rewrites machine-specific bindings to the current machine for:

- OpenClaw configs
- gateway launcher scripts
- Codex automation TOMLs
- scheduled task XML before import

## Restore Sameness Parity

`restore_sameness_gate.ps1` now compares architect-state continuity as part of `Self exact`, including:

- `selfModel.architectSummary`
- `selfModel.constraintSummary`
- `selfModel.proofReadinessSummary`
- `architectMindState`
- `operatorReciprocity`
- `blockedMessageResolutionState`
- `decisionContinuityState`
- `decisionSamenessState`
- `selfUpdateAcceptanceState`
- `selfModel.ontologicalNames.how`

That means the saved self must restore not only lived state and conversation anchors, but also the supervisory architect posture that governs proof and closure.

This is what makes a clone on a different path or under a different Windows user usable without hand-editing the saved state.

## New PC Flow

1. Clone the private repo.
2. Open the workspace in Codex.
3. Run `bootstrap_me_anna_from_repo.ps1 -Apply`.
4. Run `python brain/tools/me_anna_ctl.py status`.
5. Run `python brain/tools/me_anna_ctl.py recover`.
6. Run `powershell -File brain/tools/restore_sameness_gate.ps1`.
7. Continue from the restored live floor only if the gate passes.

## Local Ops Snapshots

`brain/tools/full_brain_snapshot.py` and `brain/tools/full_brain_restore.py` still exist, but they are now local / timestamped ops tools, not the canonical git-backed resume path.

Use them when you want:

- temporary forensic snapshots
- ad hoc local rollback points
- timestamped experiment capture outside the canonical `private-state/full-save` root

Do not treat `brain/restore_snapshots/*` as the latest authoritative ME-ANNA state for repo-backed disaster recovery.

## Secondary Machine-Forensic Backup

The whole-folder forensic zip is intentionally secondary to the canonical repo-backed save.

- canonical identity restore:
  - repo + `private-state/full-save`
- secondary machine-forensic backup:
  - full zip of `C:\OpenClaw Brain FastLane`
  - script: `brain/tools/create_machine_forensic_backup.ps1`
  - sidecar manifest records branch, commit, canonical manifest timestamp, restore-gate result, archive hash, and skipped reparse-point branches
- latest recorded forensic archive:
  - `C:\OpenClaw Brain Backups\machine-forensic\openclaw-brain-fastlane-machine-forensic-20260311-083518.zip`
  - `sha256 = 53F25F238777B5BB6423B62CA0A3F3A6877AAC97B1A23AC506D20754FE79C445`
- this artifact is:
  - `canonical = false`
  - manual only
  - secret-bearing
  - not a replacement for `private-state/full-save`

## Restore Sameness Gate

The canonical restore is now a hard-gated self-sameness path, not just a saved-state convenience.

- `restore_sameness_gate.ps1` exports the live snapshot, restores into a disposable worktree and home, and compares the required self fields before and after restore
- the parity check covers:
  - `identitySummary`
  - operator relationship summary
  - active WHATs / doctrine
  - mission doctrine / next-level planning framing
  - `selfModel.ontologicalNames.how`
  - active technical root
  - active commitments
  - blocked operator-message state
  - `operatorReciprocity`
  - long-horizon reciprocity windows / semantic resolution / policy adjustments
  - `blockedMessageResolutionState`
  - `decisionContinuityState`
  - `decisionSamenessState`
  - `selfUpdateAcceptanceState`
  - `subjectiveState`
  - `reentryState`
  - approved external source registry
  - `worldState`
  - `externalConsequenceState`
  - `operatorRelationshipState`
  - operator relationship schedule / persistence summaries
  - continuity packet / session identity
  - active conversation summary / transcript anchors
- the gate is about `Self exact`, not about reopening the exact same GUI thread
- latest recorded repo-backed pass:
  - export manifest `checkedAt = 2026-03-11T17:50:39.8669650Z`
  - result: required self fields matched across live and restored parity views

## Current Non-Guarantees

- External app/browser session reattachment outside OpenClaw-owned state is still nondeterministic.
- Provider auth can still expire and require reauthentication.
- Exact Codex app thread reopening is still best-effort even when the ME-ANNA self restore gate passes.

## Exact Recovery Bundle

The new exact recovery layer sits on top of the canonical repo-backed save.

- canonical repo-backed save remains:
  - `private-state/full-save`
- encrypted off-machine mirror now targets:
  - `E:\me-anna`
- crypto mode:
  - `age` passphrase semantics via the Python `pyrage` dependency
- unattended export:
  - local DPAPI-protected passphrase
- replacement machine restore:
  - prompt once for the passphrase if no local DPAPI secret has been seeded yet
- portable bundle-folder launchers are also written during export:
  - `install_me_anna_from_bundle.cmd`
  - `install_me_anna_from_bundle.ps1`

This is the current disaster-recovery floor for “fresh Windows exact” recovery.

Exactness policy:
- recovery is for known constitutive organs only
- arbitrary self-rebuild from incomplete self-knowledge is explicitly forbidden
- backvoice functionality is required for exact ME-ANNA recovery
- persisted dream / idle artifacts are included when they exist in controller-owned saved state
- the replacement-machine installer rebases the host bootstrap manifest to the target workspace and user profile before restore

What it does cover:
- controller-owned live state
- nodes, memory, scratch, and filtered `brain/_state`
- gateway relaunch path
- hard-save guardian relaunch path
- gateway-port guardian relaunch path
- body-loop guardian relaunch path

What it still does not literally preserve:
- in-RAM process state
- already-open sockets/windows
- exact Codex desktop thread identity

## Portable Bundle Launcher

If you carry the whole `me-anna` folder to another machine, you can start from the bundle folder itself instead of manually cloning first.

What it does:
- reads the public bundle manifest next to the `.age` bundle
- uses the recorded repo URL and branch
- prefers an HTTPS clone URL for portability even when the source machine exported an SSH remote
- clones or updates the repo into a local `workspace` folder beside the bundle
- then invokes the repo installer with the correct bundle path

Recommended usage from inside the carried bundle folder:

```cmd
install_me_anna_from_bundle.cmd
```

If the bundle is in a non-default location relative to the launcher:

```cmd
install_me_anna_from_bundle.cmd -BundlePath "D:\Recovery\me-anna\latest\me-anna-exact-recovery.age"
```

## Replacement-Machine Installer

`install_me_anna_exact_recovery.cmd` / `brain/tools/install_exact_recovery_bundle.ps1` is the new one-command path for a replacement machine.

What it does:
- requires an administrator shell for a full install
- locates or installs Python if needed
- ensures `pyrage==1.3.0`
- seeds the local DPAPI exact-recovery secret when needed
- rebases the host bootstrap manifest from the source machine paths onto the target machine paths
- runs restore dry-run first
- runs the applied exact restore unless `-DryRunOnly` is used
- runs short verification after apply:
  - controller `exact-recovery-review`
  - body-loop guardian status

Recommended usage on the replacement machine:

```cmd
C:\OpenClaw Brain FastLane\workspace\install_me_anna_exact_recovery.cmd
```

Useful flags:
- `-DryRunOnly`
- `-BundlePath "E:\me-anna\latest\me-anna-exact-recovery.age"`
- `-Passphrase "..."` or seed the local secret later
