---
id: user/preferences/live-under-the-hood-progress-visibility-2026-02-27
title: User wants live under-the-hood progress visibility during autonomous runs
kind: Preference
status: active
scope: user
tags: [preference, visibility, progress, autonomy]
created_at: 2026-02-27T14:48:00Z
updated_at: 2026-02-27T14:48:00Z
ttl_days: 30
promote_hint: true
confidence: 0.96
sources: [user]
---

# Preference

User explicitly asked for clear live updates and does not want hidden/invisible progress between milestones.

## Expected behavior
- Explain where artifacts are written and when commits happen.
- Provide concise heartbeat-style status snapshots on request.
- Flag when autonomous runs are executing but delivery is not visible in chat (e.g., delivery mode set to none).
