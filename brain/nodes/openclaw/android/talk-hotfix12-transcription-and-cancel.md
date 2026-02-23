---
id: openclaw/android/talk-hotfix12-transcription-and-cancel
title: OpenClaw Android Talk fixes for truncation and cancel reliability (hotfix12)
kind: Scratch
status: active
scope: project
tags: [openclaw, android, talk, stt, cancel, hotfix]
created_at: 2026-02-18T16:30:00Z
updated_at: 2026-02-19T21:15:05.241Z
confidence: 0.94
sources: [user, assistant]
---

# OpenClaw Android Talk fixes for truncation and cancel reliability (hotfix12)

Observed regressions after hotfix9:
- Speech often came through as only a short fragment (example: only "i tried").
- After enabling Talk, user reported they could not reliably cancel/stop listening.

Applied fixes in Android app:
- `TalkModeManager.kt`
  - Increased silence finalize window (`silenceWindowMs` to 1600ms).
  - Added recognizer timing hints:
    - `EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS`
    - `EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS`
    - `EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS`
  - Added `finalizeInFlight` guard to prevent finalize/restart races.
  - Finalize on final recognition result and on silence timeout through a single gated path.
  - Pick best recognition candidate (longest/most words) instead of always taking first result.
  - Hardened stop path so `setEnabled(false)` force-stops recognizer if state is inconsistent.
- `NodeRuntime.kt`
  - `setTalkEnabled(false)` now force-stops `talkMode` immediately (even if prefs already false).
- `RootScreen.kt` (earlier in same debug cycle)
  - Talk orb/status shown while enabled/listening/speaking, not only speaking.

Build output:
- versionCode: `202602182`
- versionName: `2026.2.18-hotfix12`
- APKs:
  - `openclaw-2026.2.18-hotfix12-debug-arm64-v8a.apk`
  - `openclaw-2026.2.18-hotfix12-debug-x86_64.apk`
- Build status: `assembleDebug` + `lintDebug` passed.
