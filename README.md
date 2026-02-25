# ME-ANNA (Fast Lane)

ME-ANNA is the upgraded fastlane execution repo.

It is not the old prototype stack. It tracks the modern lane model:
- OpenClaw extension integration (`.openclaw/extensions/brain-autorecall/*`)
- lane tooling and validators (`brain/tools/*`)
- runbooks and operational memory (`docs/*`, `brain/*`, root `*.md`)

Runtime state is intentionally excluded from git:
- `brain/_state/*`
- `brain/_backups/*`
- DB/log/jsonl artifacts

## What This Lane Does

- Executes accelerated implementation and integrated validation.
- Drives strict gate closure toward declaration readiness.
- Hands off a reproducible production baseline with evidence.

## Canonical Repositories

- ME-ANNA fastlane: `git@github.com:ceausexu/Me-Anna.git` (`me-anna`)
- ADAMU control: `git@github.com:ceausexu/Adamu.git` (`jarvis`)

## Start Here

1. Read `AGENTS.md` for execution behavior.
2. Read `docs/OPERATIONS_A_TO_Z.md` for restore and operations.
3. Read `brain/merge.md` for merge/cutover and isolation policy.

## Non-Negotiables

- Never merge runtime state across lanes.
- Never kill active soak parent or gateway/server processes.
- Never declare production without strict closeout gate PASS.
