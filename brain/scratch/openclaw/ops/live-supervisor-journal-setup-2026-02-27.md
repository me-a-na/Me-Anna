---
id: openclaw/ops/live-supervisor-journal-setup-2026-02-27
title: Live supervisor journal + latest snapshot enabled for operator visibility
kind: Decision
status: active
scope: project
tags: [openclaw, cron, visibility, journal, operations]
created_at: 2026-02-27T15:06:30Z
updated_at: 2026-02-27T15:06:30Z
ttl_days: 30
promote_hint: true
confidence: 0.95
sources: [user, cron, runtime]
---

# Decision

Per user request for real-time "under the hood" visibility without manual status asking:

## Enabled
- Cron supervisor `ff23cfed-d4e6-45e0-89b1-36dbe01b41b7` updated to:
  - append a plain-language entry every run to:
    - `brain/_state/body/live-supervisor-journal.jsonl`
  - refresh a latest human-readable snapshot every run at:
    - `brain/_state/body/live-supervisor-latest.md`
- BODY-only maintenance scope is explicitly locked in cron payload (no council/MCP/auth unless user explicitly asks).

## Verification
- Forced run completed with `status: ok`.
- Journal file contains fresh entries (`17:04` and `17:05` EET).
- Latest snapshot file exists and updates.

## Operator usage
- Live feed view: open the cron session in OpenClaw web.
- File-based view:
  - latest snapshot: `brain/_state/body/live-supervisor-latest.md`
  - full stream: `brain/_state/body/live-supervisor-journal.jsonl`
