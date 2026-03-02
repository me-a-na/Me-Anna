---
id: openclaw/ops/gateway-config-schema-output-truncation-2026-03-02
title: Gateway config schema oversized output truncation can look like an agent stop
kind: Scratch
status: active
scope: project
tags: [openclaw, gateway, config, schema, truncation, continuity]
created_at: 2026-03-02T22:32:55.6493171+02:00
updated_at: 2026-03-02T22:32:55.6493171+02:00
ttl_days: 30
promote_hint: true
confidence: 0.91
sources: [desktop_fullthing, desktop_wtfisthis, assistant]
---

# Gateway config schema oversized output truncation can look like an agent stop

## Trigger
User asked for root-cause analysis of a perceived stop and pointed at a long `gateway config schema` run ending with truncation text.

## Evidence
- `C:\Users\Ceausexu\Desktop\fullthing.txt` shows:
  - `gateway`
  - `config schema`
  - `Completed`
  (around lines 514-516 in captured file)
- `C:\Users\Ceausexu\Desktop\wtfisthis.txt` includes:
  - `. truncated (434660 chars, showing first 140000).`
  (line 3970)

## Conclusion
Apparent "stop" was caused by oversized output truncation at the relay/log boundary, not by normal command completion flow with a stable full payload.

## Operational rule
For large schema/log payloads, avoid direct full dumps in chat/log stream. Use targeted extraction or write to file first, then inspect small slices.
