# Operations A to Z

This runbook is written for disaster recovery and handoff.

Goal: if all local folders are wiped and only the Git repos remain, an operator can rebuild and run the full two-lane OpenClaw system.

## 1) What This System Is

- `ME-ANNA` (`me-anna` branch): fastlane execution lane for accelerated implementation.
- `ADAMU` (`jarvis` branch): control lane for conservative validation and rollback safety.
- Both lanes use the same integration model:
  - OpenClaw extension: `.openclaw/extensions/brain-autorecall/*`
  - Lane-local tools: `brain/tools/*`
  - Lane-local state (NOT in git): `brain/_state/*`

## 2) Hard Separation Rules

- Never copy runtime state between lanes.
- Never merge these across lanes: `brain/_state/*`, `brain/_backups/*`, `*.db`, `*.jsonl`, `*.log`, `tmp*`, `vendor/*`.
- Keep gateway ports distinct.
- Keep workspace roots distinct.

## 3) Clean Machine Prerequisites

Install:
- Git
- Node.js 20+
- Python 3.11+
- OpenClaw CLI (`openclaw.cmd` must exist in PATH)
- PowerShell 5+

Quick checks:

```powershell
git --version
node --version
python --version
openclaw.cmd --version
```

## 4) Clone Repos

Recommended roots:

```powershell
git clone git@github.com:ceausexu/Me-Anna.git "C:\OpenClaw Brain FastLane\workspace"
git -C "C:\OpenClaw Brain FastLane\workspace" checkout me-anna

git clone git@github.com:ceausexu/Adamu.git "C:\OpenClaw Brain\workspace"
git -C "C:\OpenClaw Brain\workspace" checkout jarvis
```

## 5) Verify Integration Files Exist

In each lane, confirm:
- `.openclaw/extensions/brain-autorecall/index.ts`
- `.openclaw/extensions/brain-autorecall/openclaw.plugin.json`
- `brain/tools/*`

## 6) Enable Plugin Per Lane

Fastlane:

```powershell
openclaw.cmd --profile fastlane plugins enable brain-autorecall
```

Control lane:

```powershell
openclaw.cmd plugins enable brain-autorecall
```

## 7) Gateway Startup

Use separate terminals.

Fastlane gateway:

```powershell
openclaw.cmd --profile fastlane gateway run --port 18790 --bind loopback
```

Control lane gateway (example):

```powershell
openclaw.cmd gateway run --port 18789 --bind loopback
```

Health checks:

```powershell
openclaw.cmd --profile fastlane status --json
openclaw.cmd status --json
```

## 8) Soak Operation

Fastlane soak:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\start_sqlite_soak.ps1" -DurationHours 24 -CadenceSeconds 120 -ProcessTimeoutSeconds 45 -Workspace "C:\OpenClaw Brain FastLane\workspace" -OpenclawCmd "openclaw.cmd" -Profile fastlane
```

Control lane soak:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain\workspace\brain\tools\start_sqlite_soak.ps1" -DurationHours 24 -CadenceSeconds 120 -ProcessTimeoutSeconds 35 -Workspace "C:\OpenClaw Brain\workspace" -OpenclawCmd "openclaw.cmd"
```

Status files:
- Fastlane: `C:\OpenClaw Brain FastLane\workspace\brain\_state\soak\sqlite-soak-latest.json`
- Control: `C:\OpenClaw Brain\workspace\brain\_state\soak\sqlite-soak-latest.json`

## 9) Continuity Stage Control

Fastlane:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\set_continuity_rollout_stage.ps1" -Stage active100 -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Profile fastlane
```

Control lane:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain\workspace\brain\tools\set_continuity_rollout_stage.ps1" -Stage active100 -WorkspaceRoot "C:\OpenClaw Brain\workspace"
```

## 10) Closeout Gate Pack (Strict)

Run for the lane being declared ready.

Fastlane examples:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_integrity_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\continuity_stage_gate_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\policy_tuner_eval_suite.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-runs 8
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\phase9_promotion_readiness.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --tail-modern 8 --min-modern-runs 8
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\sqlite_sovereignty_drill.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --surface both --prompt-token "postsoak-token-a" --max-gap-rows 20
```

Strict policy:
- Any gate FAIL => no declaration.
- Fix smallest failing slice first, rerun failed gate, then rerun full pack.

## 11) Evidence Freeze and Baseline

Collect and archive:
- `brain/_state/soak/*`
- `brain/_state/reports/*`
- DB snapshot (`brain/_state/brain.db`)
- backup zip to `brain/_backups/*`

Record:
- commit hash
- gate outputs
- declaration timestamp
- rollback target

## 12) Animation (Internal Voice) Phase

Only start after strict declaration gates are all PASS.

Phase entry constraints:
- read-only + plan-writing only at first
- no autonomous risky actions
- maintain safety floors and verifier requirements

Recommended v1 objects:
- `future_plans`
- `plan_runs`
- `evidence_refs`
- `body_state`

## 13) Troubleshooting

If CLI wrapper hangs on soak turns:
- trust lane evidence (`runs` + gate metrics), not blank shells
- reap stale child agent processes only
- never kill soak parent process or gateway process

If gateway unreachable:
- verify listener port
- verify profile/port pairing
- restart only affected gateway

## 14) Recovery Checklist

If a machine is rebuilt:
1. Install prerequisites.
2. Clone both repos and checkout lane branches.
3. Enable plugin in each lane.
4. Start gateways on separate ports.
5. Run smoke status commands.
6. Resume soak/gate workflow using lane-local scripts.
7. Recreate runtime state naturally from operation (state is not git-tracked by design).

## 15) Source-of-Truth Files

- Fastlane integration runbook details: `brain/merge.md`
- Lane tools: `brain/tools/*`
- Identity/operating rules: `AGENTS.md`, `SOUL.md`, `TASKLIST.md`

Keep this file updated whenever command signatures, paths, ports, or gate criteria change.
