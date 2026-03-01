---
id: user/preferences/screenshot-minimal-resolution
title: Keep screenshot loop frequent but use minimal workable resolution
kind: Scratch
status: active
scope: user
tags: [preference, desktop, screenshot, tokens]
created_at: 2026-02-17T18:49:10Z
updated_at: 2026-02-18T17:49:15.899Z
confidence: 0.93
sources: [user]
---

# Keep screenshot loop frequent but use minimal workable resolution

User wants frequent verification screenshots after each task step, but with minimal resolution to reduce context/token usage.

Implemented default in desktop screenshot script:
- `MaxWidth` default set to `1600` (downscaled from full virtual screen).
- Still capture after each action in the loop.
