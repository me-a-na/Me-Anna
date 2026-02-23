# ME-ANNA (Fast Lane)

This repository is the fastlane execution lane in the OpenClaw dual-lane system.

It contains:
- OpenClaw extension integration (`.openclaw/extensions/brain-autorecall/*`)
- Fastlane operational tools (`brain/tools/*`)
- Runbooks, decisions, and memory nodes (`brain/*`, `memory/*`, `AGENTS.md`)

It intentionally does NOT track runtime state artifacts such as:
- `brain/_state/*`
- `brain/_backups/*`
- local DB/log/jsonl outputs
- local machine config outside the repo root

## Start Here (If Restoring From Scratch)

Read:
- `docs/OPERATIONS_A_TO_Z.md`

That document is the full operator runbook for wipe/recovery, lane startup, soak, gates, and closeout.

## Canonical Repos

- Fast lane (this repo): `git@github.com:ceausexu/Me-Anna.git` (branch `me-anna`)
- Control lane: `git@github.com:ceausexu/Adamu.git` (branch `jarvis`)

## Safety Rules

- Keep fastlane and control runtime states fully isolated.
- Do not merge `brain/_state`, backups, logs, or DB files across lanes.
- Use strict evidence gates before any production declaration.
