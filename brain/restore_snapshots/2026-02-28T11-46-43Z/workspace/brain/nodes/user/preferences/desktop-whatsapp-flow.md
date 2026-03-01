---
id: user/preferences/desktop-whatsapp-flow
title: Desktop-only WhatsApp control flow and communication style
kind: Scratch
status: active
scope: user
tags: [preference, desktop, whatsapp, automation, communication]
created_at: 2026-02-17T21:32:50Z
updated_at: 2026-02-18T17:49:15.926Z
confidence: 0.95
sources: [user]
---

# Desktop-only WhatsApp control flow and communication style

User decision:
- Use **desktop control flow only** for WhatsApp tasks (no full WhatsApp channel account linking).
- Keep current chat/session intact while automating WhatsApp (open in a **new tab** when asked, not a new window).
- During long action loops, do **brief live check-ins** so the user is not left in silence.
- For pixel clicks from screenshots, apply scale conversion reliably (use `click-from-shot.ps1`) and verify each step with a new screenshot.

User explicit request:
- Learn and retain this entire flow as both reusable skill behavior and brain memory for future runs.
