---
id: openclaw/autonomy/dual-surface-authority-gates-phase1-3-2026-03-03
title: Dual-surface authority guardrails delivered (Phase 1/2/3)
kind: Decision
status: active
scope: project
tags: [openclaw, autonomy, headvoice, authority, plan-execute, safety]
created_at: 2026-03-03T12:05:25Z
updated_at: 2026-03-03T12:05:25Z
ttl_days: 30
promote_hint: true
confidence: 0.93
sources: [session-summary, code, git, tool-output]
---

# Summary

Implemented strict dual-surface authority behavior across main/internal voice paths.

## What is now enforced

1. `main` can use PLAN/EXECUTE.
2. `internal_voice` is PLAN-only; execute attempts are clamped and audited.
3. Hard execute-authority ingress gate at `adopt_mutation` (deny by default unless explicit authority envelope is valid).
4. Mode indicator contract (`requested/effective/next`) plus auto-return-to-PLAN after one execute step.

## Evidence

- Commits:
  - `5c06a2c` (PLAN-only internal voice guard + audit routing)
  - `3ab0421` (hard mutation execute authority gate)
  - `c08e003` (mode indicator + auto-return semantics)
- Self-tests:
  - `headvoice_mailbox_selftest.py` PASS `8/8`
  - `body_v1_execute_authority_selftest.py` PASS `5/5`

## Notes

User preference alignment remains explicit: plan-first with user, and always-checkpoint PASS/FAIL/BLOCKED enforcement for bounded actions.