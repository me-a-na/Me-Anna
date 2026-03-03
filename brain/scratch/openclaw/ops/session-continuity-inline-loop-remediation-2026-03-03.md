---
id: openclaw/ops/session-continuity-inline-loop-remediation-2026-03-03
title: Session Continuity auto-injected inline loop still present; fail-closed remediation queued
kind: Decision
status: active
scope: project
tags: [openclaw, continuity, brain-autorecall, sqlite, remediation]
created_at: 2026-03-03T12:05:25Z
updated_at: 2026-03-03T12:05:25Z
ttl_days: 21
promote_hint: true
confidence: 0.9
sources: [session-summary, code, runtime-state, gateway-config]
---

# Problem snapshot

`Session Continuity (auto)` still showed polluted prompt previews containing injected continuity text inline (one-line form), despite the previous stripping patch.

## Confirmed runtime/code context

- Plugin file: `.openclaw/extensions/brain-autorecall/index.ts`
- Continuity state path: `brain/_state/session-continuity.json`
- Continuity capture path uses sanitized preview (`sanitizePromptForCapture` + `stripAutoInjectedContextFromPrompt` + recency selection).
- Observed live contamination persisted for `agent:main:main` (high run count; recent preview included literal `Session Continuity (auto): ...`).
- Gateway config context at investigation time:
  - `sqliteStateAuthority = "sqlite"`
  - `sqliteStateMirrorJsonWrites = false`
  - `sqliteStateReadFallbackToJson = true`
  - `sqliteStateWriteFallbackToJsonOnError = true`

## Decided remediation path

1. Extend sanitization to catch inline/one-line auto-injected continuity blocks (fail-closed when suspicious).
2. Enforce strict transcript-tail sourcing for recent prompts when sanitized preview is empty/suspect.
3. Repair/reseed contaminated continuity prompt stats for main session.
4. Apply controlled restart via gateway-restart-autoresume skill and re-verify live behavior.