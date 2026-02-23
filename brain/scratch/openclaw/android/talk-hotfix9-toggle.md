---
id: openclaw/android/talk-hotfix9-toggle
title: OpenClaw Android Talk toggle mode (tap to start/stop)
kind: Scratch
status: active
scope: project
tags: [openclaw, android, talk, toggle, hotfix]
created_at: 2026-02-17T22:13:31Z
updated_at: 2026-02-17T22:13:31Z
ttl_days: 30
promote_hint: true
confidence: 0.95
sources: [user, assistant]
---

# OpenClaw Android Talk toggle mode (tap to start/stop)

User asked to remove hold-to-talk behavior because hold was unstable/annoying.

Implemented in `RootScreen.kt`:
- Replaced center hold control with toggle control.
- New interaction: tap once to start Talk Mode, tap again to stop.
- Permission check remains before enabling recording.

Build output:
- versionCode: `202602178`
- versionName: `2026.2.17-hotfix9`
- APK: `openclaw-2026.2.17-hotfix9-debug.apk`
- Desktop copy path: `C:\Users\Ceausexu\Desktop\openclaw-2026.2.17-hotfix9-debug.apk`
