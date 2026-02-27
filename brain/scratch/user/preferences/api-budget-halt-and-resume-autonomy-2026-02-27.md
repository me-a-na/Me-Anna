---
id: user/preferences/api-budget-halt-and-resume-autonomy-2026-02-27
title: When API budget is low, halt autonomy and resume at specified time
kind: Preference
status: active
scope: user
tags: [preference, api-budget, autonomy, scheduling]
created_at: 2026-02-27T05:45:30Z
updated_at: 2026-02-27T05:45:30Z
ttl_days: 60
promote_hint: true
confidence: 0.95
sources: [user]
---

# Preference

User wants explicit budget-aware execution control:

- If API budget nears limit, pause autonomous slice execution immediately.
- Resume at the user-specified local time (example in this run: resume at 07:10 local).
- Avoid wasting remaining budget on low-priority chatter; prioritize core progress steps only.
