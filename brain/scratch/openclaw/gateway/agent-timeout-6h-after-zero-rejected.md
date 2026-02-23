---
id: openclaw/gateway/agent-timeout-6h-after-zero-rejected
title: Agent timeout set to 6h after timeoutSeconds=0 was rejected
kind: Scratch
status: active
scope: project
tags: [openclaw, gateway, timeout, config]
created_at: 2026-02-18T16:31:00Z
updated_at: 2026-02-18T16:31:00Z
ttl_days: 30
promote_hint: true
confidence: 0.93
sources: [user, assistant]
---

# Agent timeout set to 6h after timeoutSeconds=0 was rejected

User requested removing embedded run timeouts due repeated:
- `embedded run timeout ... timeoutMs=600000`
- profile timeout/failover logs.

Findings:
- Default per-turn embedded timeout is 10 minutes via `resolveAgentTimeoutSeconds` default (`600`).
- Runtime reads timeout from `agents.defaults.timeoutSeconds`.
- Config patch with `timeoutSeconds: 0` failed validation in current gateway config schema.

Action taken:
- Applied config patch with `agents.defaults.timeoutSeconds = 21600` (6 hours) as closest valid no-timeout behavior.
- Gateway restarted successfully after patch (expected behavior for config changes).

Operational note:
- Restart-causing config changes should be warned explicitly beforehand (user preference already captured under `user/preferences/warn-before-gateway-restart`).
