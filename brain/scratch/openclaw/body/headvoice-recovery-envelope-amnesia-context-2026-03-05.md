---
id: openclaw/body/headvoice-recovery-envelope-amnesia-context-2026-03-05
title: Headvoice recovery envelope and user-intent context for drift/amnesia
kind: Scratch
status: active
scope: project
tags: [openclaw, headvoice, backvoice, continuity, amnesia, context]
created_at: 2026-03-05T17:26:00Z
updated_at: 2026-03-05T17:26:00Z
ttl_days: 14
promote_hint: true
confidence: 0.9
sources: [user, code]
---

# Increment

Implemented bounded context-enrichment for backvoice advisory prompts to improve session drift/amnesia recovery.

## What changed

1. `brain/tools/headvoice_dreamer_tick.py`
   - Added `extract_user_intent(...)` so the real user ask is extracted from auto-wrapped inbound text.
   - Added `recovery_envelope_latest.json` generation under:
     - `brain/_state/body/headvoice/recovery_envelope_latest.json`
   - Envelope now includes:
     - latest user intent/preview
     - conversation tail
     - latest error signatures
     - latest exec event summary
     - read-only continuity paths (main session file, error events, runs log, tool-results root, gateway lifecycle dirs)
   - Dispatch now carries envelope path and context fields for both `query` and `unsolicited` modes.

2. `brain/tools/headvoice_direct_router.py`
   - Query prompt now injects:
     - `user_preview`
     - `recovery_envelope_path`
     - key continuity paths
   - Added explicit instruction:
     - if main reports context drift/session amnesia, read recovery envelope first, then verify with session/history/error logs.

## Safety/authority

- No execute authority changes.
- Backvoice remains read-only/advisory-only under existing deny-first policy and tool contract.

## Evidence

- Commit: `a857962`
- Smoke query dispatch: `hd_20260305T172425Z_d5f195`
- Smoke emitted reply id: `hr_20260305T172442Z_aaeb3f`
