---
id: user/preferences/default-subagent-offload-for-heavy-tasks
title: Default to sub-agent offload for heavy/noisy tasks to protect main context
kind: Preference
status: active
scope: user
tags: [preference, subagent, context, orchestration]
created_at: 2026-02-28T14:49:30Z
updated_at: 2026-02-28T14:49:30Z
ttl_days: 90
promote_hint: true
confidence: 0.98
sources: [user]
---

# Preference

User explicitly approved this as default behavior going forward:
- Use sub-agents by default for heavy/noisy multi-step tasks.
- Keep the main session lean by returning concise summarized results.
- Keep simple/quick tasks in the main session.

Operator confirmation context:
- 2026-02-28 (Telegram):
  - "Yes. Default forever from now on? How? How will you instruct yourself to do this without forgetting?"
  - follows prior confirmation to make sub-agent use the default pattern.
