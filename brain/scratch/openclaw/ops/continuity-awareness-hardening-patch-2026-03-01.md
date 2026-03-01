---
id: openclaw/ops/continuity-awareness-hardening-patch-2026-03-01
title: Continuity + awareness hardening patch applied after research review
kind: Scratch
status: active
scope: project
tags: [openclaw, continuity, awareness, mission, hardening]
created_at: 2026-03-01T11:05:16.6487433Z
updated_at: 2026-03-01T11:05:16.6487433Z
ttl_days: 30
promote_hint: true
confidence: 0.9
sources: [user, research_txt, tool_output, git]
---

# Continuity + awareness hardening patch (2026-03-01)

## Trigger
User approved implementation of the research-backed patch list to reduce:
- thread continuity loss after context/reset/restart events
- awareness lag between body state and interactive chat
- mission anchor drift in reduced prompt modes

## Patch checklist (executed)

1) **Mission anchor reinjection in all prompt modes** ✅
- File: `vendor/openclaw-src/src/agents/system-prompt.ts`
- Change: prompt mode `none` now keeps identity + mission vector line (previously identity only).

2) **Body -> interactive awareness bridge (pull, not push)** ✅
- File: `vendor/openclaw-src/src/agents/bootstrap-files.ts`
- Change: normal runs now auto-inject body snapshot context from:
  - `brain/_state/body/live-supervisor-latest.md`
- Guardrails:
  - only for `runMode=normal`
  - truncated to bounded tail (`6000` chars)
  - warning emitted on truncation

3) **Continuity sanity guard before model speak** ✅
- File: `vendor/openclaw-src/src/agents/pi-embedded-runner/run/attempt.ts`
- Change: when prompt appears continuation-like but `before_agent_start` did not prepend continuity context:
  - injects a `CONTINUITY_SANITY_GUARD` prefix
  - instructs verify-first behavior (`memory_search` + `memory_get`, explicit uncertainty if unresolved)
  - logs warning + cache-trace stage

## Validation run

### PASS
- `npx vitest run src/auto-reply/reply/route-reply.test.ts`
  - result: `1 passed, 16 passed`

### Environment-limited (expected in this trimmed vendor snapshot)
- `npx vitest run src/agents/pi-embedded-runner/run/attempt.test.ts src/agents/pi-embedded-helpers.buildbootstrapcontextfiles.test.ts`
  - blocked by missing package/module dependencies in snapshot (`@mariozechner/pi-ai`, `../../config/config.js` import chain)

## Commits
- `580afd2` — `hardening: add continuity sanity guard + body status context pull`
- `d2f5c5a` — `fix(vendor): restore minimal outbound runtime harness for route-reply test`

## Notes
- Patch stays fail-closed and bounded:
  - no unsolicited chat injection
  - no safety-floor relaxation
  - no gateway lifecycle mutation
- Scope is runtime prompt assembly + context injection only.
