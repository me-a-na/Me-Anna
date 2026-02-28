---
id: openclaw/ops/windows-exec-guardrail-reinforcement-2026-02-28
title: Windows exec guardrail reinforcement from repeated shell/argument failures
kind: Decision
status: active
scope: project
tags: [openclaw, ops, windows, exec, shell, guardrail, lessons]
created_at: 2026-02-28T14:02:00Z
updated_at: 2026-02-28T14:02:00Z
ttl_days: 30
promote_hint: true
confidence: 0.9
sources: [auto-context]
---

# Windows exec guardrail reinforcement (2026-02-28)

## Durable pattern reinforced

Recent continuity and policy telemetry shows repeated failures tied to shell/command-shape mismatch and blind retries.

Observed recurring signatures in recent context:
- `exec.missing-binary.get-childitem`
- `exec.shell.parse-error`
- `tool.exec.error.81376521cd`
- `tool.exec.error.0737af743b`

Enforced policy signals in the same context:
- `tool.read.error.d5f9ae1bb1`: inspect stderr/details before retry
- `tool.cron.error.62bec79459`: inspect stderr/details before retry
- `tool.exec.error.5673752467`: inspect stderr/details before retry
- `exec.shell.parse-error`: use shell-native syntax for current runtime

## Operational rule

For Windows/OpenClaw fastlane execution:
1. Use explicit shell invocation for complex commands (`powershell -NoProfile -Command "..."`).
2. Prefer short, shell-native commands over fragile long one-liners.
3. On failure, inspect stderr/details first; then adjust args/env/command structure before retrying.
4. Treat `missing-binary` for shell builtins (e.g., `Get-ChildItem`) as shell mismatch, not as path/file absence.

## Why promote

This pattern is now repeatedly enforced across multiple tool classes (read/exec/cron), so it should become durable operator guidance rather than remain transient.