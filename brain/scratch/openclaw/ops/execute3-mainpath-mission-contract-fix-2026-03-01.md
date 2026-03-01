---
id: openclaw/ops/execute3-mainpath-mission-contract-fix-2026-03-01
title: Execute3 patch applied: enforce mission contract on non-routed main reply path
kind: Scratch
status: active
scope: project
tags: [openclaw, mission-contract, outbound, dispatch, execute3]
created_at: 2026-03-01T14:15:53.0198318Z
updated_at: 2026-03-01T14:15:53.0198318Z
ttl_days: 30
promote_hint: true
confidence: 0.9
sources: [user, execute3_txt, git, tool_output]
---

# Execute3 patch summary (2026-03-01)

## Trigger
User requested execution of `C:\Users\Ceausexu\Desktop\execute3.txt` and provided desktop patch intent (`me-anna-mission-contract-mainpath.patch`).

## Changes applied
1) `vendor/openclaw-src/src/auto-reply/reply/outbound-contracts.ts`
- Imported `isSilentReplyText` from `../tokens.js`.
- Added silent token bypass in contract classifier so `NO_REPLY` payloads are not transformed into mission BLOCKED fallbacks.

2) `vendor/openclaw-src/src/auto-reply/reply/dispatch-from-config.ts`
- Imported `validateAndNormalizeFinalText`.
- Applied validator on **non-routed** `dispatcher.sendFinalReply(...)` paths:
  - fast-abort final payload path
  - standard final reply path

3) `vendor/openclaw-src/src/auto-reply/reply/outbound-contracts.test.ts`
- Added coverage asserting `NO_REPLY` is classified as `bypass`.

## Validation
- PASS: `npx vitest run src/auto-reply/reply/outbound-contracts.test.ts src/auto-reply/reply/route-reply.test.ts`
  - `25/25` tests passed.

## Known environment limitation
- `dispatch-from-config.test.ts` could not run in this trimmed vendor snapshot due missing module chain (`../../config/sessions.js` import target absent in snapshot).

## Notes
- Desktop patch file was syntactically corrupt for direct `git apply`; equivalent edits were applied manually.
