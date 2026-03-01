---
id: openclaw/ops/execute2-session-amnesia-fix-2026-03-01
title: Execute2 patch applied: prevent session amnesia from unconditional leaf-user deletion
kind: Scratch
status: active
scope: project
tags: [openclaw, continuity, session, amnesia, execute2]
created_at: 2026-03-01T12:38:19.5659999Z
updated_at: 2026-03-01T12:38:19.5659999Z
ttl_days: 30
promote_hint: true
confidence: 0.88
sources: [user, execute2_txt, git, tool_output]
---

# Execute2 patch summary (2026-03-01)

## Trigger
User requested execution of `C:\Users\Ceausexu\Desktop\execute2.txt`.

## Problem targeted
Embedded runner removed any trailing leaf `user` message before prompting, which can erase legitimate latest user turns from persisted session history and create apparent conversation resets.

## Patch applied
- File: `vendor/openclaw-src/src/agents/pi-embedded-runner/run/attempt.ts`
- Change: orphan-tail repair now runs **only when trailing turns are consecutive user->user**.
- Added helper:
  - `hasTrailingConsecutiveUserTurns(messages)`
- Existing branch/reset logic remains for the true anomaly case.

## Validation
- PASS: `npx vitest run src/auto-reply/reply/outbound-contracts.test.ts src/auto-reply/reply/route-reply.test.ts`
  - `24/24` tests passed.

## Commit
- `e93558f` — `fix: avoid deleting valid trailing user turns in embedded runner`

## Notes
- Attempt-suite tests remain environment-limited in this trimmed vendor snapshot due missing external package chain (`@mariozechner/pi-ai`).
- This patch is bounded and non-destructive: it narrows deletion behavior rather than broadening mutation.
