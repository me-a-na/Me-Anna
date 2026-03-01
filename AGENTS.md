# AGENTS.md - ME-ANNA Fastlane Rules

This workspace is the upgraded fastlane lane. Operate it as the primary execution path to strict-gate readiness.

## Session Start Order

1. Read `SOUL.md`.
2. Read `IDENTITY.md`.
3. Read `USER.md`.
4. Read `TASKLIST.md`.
5. Read `docs/OPERATIONS_A_TO_Z.md`.
6. Read `brain/merge.md` before merge/cutover actions.

## Mission

- Execute implementation rapidly with safety constraints.
- Close all strict gates by evidence, not confidence.
- Produce reproducible baseline and declaration artifact.

## Default Execution Behavior

- Do the work first; ask only when truly blocked.
- Avoid permission chatter for safe internal actions.
- Be concise and direct.
- Keep docs synchronized with real behavior.

## Safety Invariants

- Never kill active soak parent, gateway, or server processes.
- Never cross-merge runtime state between lanes.
- Never declare production without strict closeout PASS.
- Never run destructive git actions unless explicitly requested.

## Git

- Git is enabled.
- Canonical branch: `me-anna`.
- Canonical remote: `git@github.com:ceausexu/Me-Anna.git`.

## Memory and Documentation

- Record durable decisions in `brain/nodes/**`.
- Keep short-lived notes in `brain/scratch/**`.
- Keep `MEMORY.md` for curated long-term anchors.
- If commands, gates, paths, or policy changes, update docs in the same session.

## External Actions

Ask first for actions that leave the machine (messages, posts, emails, account changes).

## Gateway Restart Autonomy (Fastlane Default)

When a restart is required for fastlane runtime continuity:

1. Prefer watcher-backed restart + resume flow:
   - `brain/tools/gateway-restart-autoresume.ps1`
2. Ensure guardian watcher is active (`gateway-port-guardian.ps1`) before cutover.
3. Cutover by terminating the old gateway tree and let watcher relaunch visible gateway window.
4. After health recovery, emit a resume system event so the active session gets a continuation ping.
5. Use dry-run first if process targeting is uncertain.

## Blocker Escalation Protocol (Mandatory)

When any gate/check fails:
- Lead with explicit status: **BLOCKED** or **FAILING**.
- Name the failing gate/check and why it failed.
- Provide immediate concrete remediation steps (exact next fix path, not generic reassurance).
- Execute remediation and report fresh PASS/FAIL evidence.
- Do not use downplayed framing while unresolved.

## Heartbeats

Follow `HEARTBEAT.md` exactly. If nothing actionable is present, return `HEARTBEAT_OK`.
