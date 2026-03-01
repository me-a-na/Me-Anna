---
id: openclaw/android/talk-hotfix7
title: OpenClaw Android Talk hold-to-talk fix (hotfix7)
kind: Scratch
status: active
scope: project
tags: [openclaw, android, talk, hold-to-talk, hotfix]
created_at: 2026-02-17T18:36:00Z
updated_at: 2026-02-17T18:43:24.073Z
confidence: 0.88
sources: [assistant, user]
---

# OpenClaw Android Talk hold-to-talk fix (hotfix7)

Recent regression: hold-to-talk could cancel almost immediately ("mic opens for microsecond").

Applied/finalized fix in `RootScreen.kt`:
- Use stable gesture key: `pointerInput(Unit)` (instead of `pointerInput(active)`) to avoid cancellation on state recomposition.
- Keep center overlay/orb from interfering with hold path by showing it only while speaking.

Build/version:
- `versionName`: `2026.2.17-hotfix7`
- APK: `C:\Users\Ceausexu\Desktop\openclaw-2026.2.17-hotfix7-debug.apk`

Context:
- User asked for center hold-to-talk behavior and confirmed install flow via WhatsApp desktop transfer.
