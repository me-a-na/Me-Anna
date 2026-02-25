# BOOTSTRAP.md - ME-ANNA Operational Bootstrap

Use this file when restoring or validating a fresh fastlane checkout.

## 1) Confirm Workspace

- Path target: `C:\OpenClaw Brain FastLane\workspace`
- Branch target: `me-anna`
- Remote target: `git@github.com:ceausexu/Me-Anna.git`

## 2) Prerequisite Checks

```powershell
git --version
node --version
python --version
openclaw.cmd --version
```

## 3) Core Docs to Read

1. `AGENTS.md`
2. `SOUL.md`
3. `docs/OPERATIONS_A_TO_Z.md`
4. `brain/merge.md`

## 4) Fastlane Startup

```powershell
openclaw.cmd --profile fastlane plugins enable brain-autorecall
openclaw.cmd --profile fastlane gateway run --port 18790 --bind loopback
```

Optional status check:

```powershell
openclaw.cmd --profile fastlane status --json
```

## 5) Keep Invariants

- Do not copy runtime state across lanes.
- Do not stop active soak parent/gateway/server without explicit intent.
- Do not declare readiness without strict closeout PASS.

## 6) If Anything Looks Outdated

Update markdown immediately in the same session. This repository is an operator source of truth.
