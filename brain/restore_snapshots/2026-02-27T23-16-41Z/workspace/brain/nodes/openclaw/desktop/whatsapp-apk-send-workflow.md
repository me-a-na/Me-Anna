---
id: openclaw/desktop/whatsapp-apk-send-workflow
title: Desktop workflow to send APK via WhatsApp Web when channel target lookup fails
kind: Scratch
status: active
scope: project
tags: [openclaw, desktop, whatsapp, automation, workaround]
created_at: 2026-02-17T18:36:00Z
updated_at: 2026-02-17T18:43:24.080Z
confidence: 0.78
sources: [assistant]
---

# Desktop workflow to send APK via WhatsApp Web when channel target lookup fails

Observed:
- `message.send` with `channel=whatsapp` and target name `Romeo` failed (`Unknown target`).

Successful workaround:
1. Focus WhatsApp Web conversation on desktop.
2. Open Explorer and select APK.
3. Copy selected file (`Ctrl+C`).
4. Paste in WhatsApp Web composer (`Ctrl+V`) to attach.
5. User taps green send arrow to complete send.

Use this when connector directory lookup fails but an active web chat is already open.
