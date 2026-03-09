# Telegram hotfix — disable normal-mode mission-label BLOCKED fallback (2026-03-05)

## Problem
Telegram received protocol fallback text (`MAIN MISSION CHECKPOINT ... mission_labels_missing`) instead of intended assistant replies.

## Root cause
Outbound reply contract enforced mission-label formatting on normal main-session replies and replaced non-conforming text with BLOCKED fallback.

## Changes
1) Source behavior narrowed to audit-only enforcement:
- `vendor/openclaw-src/src/auto-reply/reply/outbound-contracts.ts`
  - Main-session mission-label enforcement now applies only when `runMode === "audit_ro"`.
  - Normal mode bypasses mission-label blocking.

2) Tests updated:
- `vendor/openclaw-src/src/auto-reply/reply/outbound-contracts.test.ts`
  - Added normal-mode bypass expectations.
  - Kept blocked fallback validation only for `audit_ro` mode.

3) Runtime hotfix on active global bundle:
- `C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\reply-B_4pVbIX.js`
  - Removed normal main-session BLOCKED fallback substitution in `normalizeFinalMainReplyPayload(...)`.

## Validation
- PASS: `npx vitest run src/auto-reply/reply/outbound-contracts.test.ts` (11/11)
- PASS: `node --check C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\reply-B_4pVbIX.js`
- Gateway reload triggered via `gateway.restart`.
