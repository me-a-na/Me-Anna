---
id: openclaw/ops/full-brain-restore-mode-include-secrets-2026-02-28
title: "Preference: FULL_BRAIN snapshots must include profiles/secrets for instant recovery"
kind: Preference
status: active
scope: project
tags: [openclaw, continuity, restore, snapshots, secrets, preference]
created_at: 2026-02-27T22:44:41Z
updated_at: 2026-02-27T22:44:41Z
ttl_days: 30
promote_hint: true
confidence: 0.94
sources: [user, cron, docs]
---

# Preference: FULL_BRAIN snapshots must include profiles/secrets for instant recovery

## User directive

User explicitly requested FULL_BRAIN continuity snapshots to include everything (profiles + secrets) for instant recovery when resuming from another location/device context.

## Applied operational state

- Snapshot cron `326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb` was updated to use `--include-secrets`.
- Job name now: `full-brain-snapshot-full`.
- Snapshot cadence remains no-spam + assistant-activity trigger.
- Docs were updated to reflect that current scheduled mode includes secrets.

## Related short-window execution intent

In the same exchange, user confirmed using both learning loops during the remaining C3 window hours:
- done-done pipeline cycle
- compare/winner cycle

(Operationally installed as dedicated C3 monitoring cron in this window.)
