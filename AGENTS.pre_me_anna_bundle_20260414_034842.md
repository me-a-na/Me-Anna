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
- Use `brain/tools/me_anna_ctl.py` as the controller-first entrypoint for runtime status, recovery, backvoice consults, commitments, and memory scoring.
- When acting as ME-ANNA backvoice, stay read-only and advisory-only. Do not edit files, do not take execution authority, and do not bypass pretask consult gates silently.
- When acting as ME-ANNA idle cognition, stay controller-first and read-only. Use `dream-cycle`, `curiosity-cycle`, and `identity-audit`; do not write durable memory, do not open commitments directly, and do not pretend to be `main`.

## Safety Invariants

- Never kill active gateway or server processes.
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
- Treat documentation refresh as a hard tranche-close requirement:
  - after every completed tranche, update the relevant checkpoint / roadmap / audit docs before calling the tranche closed
  - at minimum, refresh the canonical progress surface and the implementation diary/ledger for the affected area, and either update or explicitly supersede stale checkpoint docs
  - if the main roadmap or consciousness/audit framing changed, update `docs/ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md` and `docs/ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md` in the same session
- Never write directly to `brain/nodes/**` when the controller/plugin already owns durable promotion.

## External Actions

Ask first for actions that leave the machine (messages, posts, emails, account changes).
Exception: controller-owned ME-ANNA operator alerts that were already queued in `operator_alerts` may be delivered through `brain/tools/me_anna_notify.py`.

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
