---
id: openclaw/config/timezone-fix-runtime-restart-status-2026-02-27
title: Timezone display fix applied in config; runtime lifecycle restart still policy-gated
kind: Scratch
status: active
scope: project
tags: [openclaw, timezone, config, runtime, lifecycle]
created_at: 2026-02-27T02:15:00Z
updated_at: 2026-02-27T02:15:00Z
ttl_days: 30
promote_hint: true
confidence: 0.87
sources: [user, tool-verification]
related: [openclaw/config/timezone-local-display-fix-2026-02-27]
---

# Runtime status after timezone fix

Confirmed config keys now set in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:

- `agents.defaults.userTimezone = Europe/Bucharest`
- `agents.defaults.envelopeTimezone = Europe/Bucharest`
- `agents.defaults.timeFormat = 24`
- `agents.defaults.envelopeTimestamp = on`
- `agents.defaults.envelopeElapsed = on`

Backup file exists:
- `openclaw.json.backup-tz-20260227-014459`

Operational note:
- User-facing time rendering should follow local timezone config.
- Some low-level gateway/tool log timestamps can still appear in UTC format; report local equivalent when summarizing.
- Gateway lifecycle actions remain confirmation-gated (`blockGatewayLifecycleUnlessExplicit`), so restart timing requires explicit user authorization.
