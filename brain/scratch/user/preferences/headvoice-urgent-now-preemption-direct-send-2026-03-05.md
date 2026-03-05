---
id: user/preferences/headvoice-urgent-now-preemption-direct-send-2026-03-05
title: Preference: main advice to backvoice should be direct and preempt urgent-now
kind: Preference
status: active
scope: user
tags: [preference, headvoice, backvoice, urgency, routing]
created_at: 2026-03-05T03:38:14Z
updated_at: 2026-03-05T03:38:14Z
ttl_days: 45
promote_hint: true
confidence: 0.96
sources: [user]
---

# Preference: main advice to backvoice should be direct and preempt urgent-now

User preference confirmed:

1. Intentional main->backvoice advice should use direct send path (not mailbox-only waiting).
2. If main marks a matter as urgent/"now", backvoice should pause current thought and answer that inquiry first.
3. If direct send fails, queue fallback is acceptable only as lossless backup (request must not be dropped).
4. Keep xhigh for main/backvoice only; avoid xhigh as default for new automation.
