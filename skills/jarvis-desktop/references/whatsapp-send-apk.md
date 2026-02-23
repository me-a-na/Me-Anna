# WhatsApp Web APK Send Playbook (Deterministic)

Use this when the user asks to send an APK/file via desktop WhatsApp Web.

## Rules

1. Perform **one UI action per loop**, then screenshot and verify.
2. Prefer **visible target click** over search/hotkeys.
3. If target chat is visible in left list, click that row directly.
4. Do not use `Ctrl+A` in WhatsApp unless the user explicitly asks.
5. Do not use `Ctrl+F` unless the target chat is not visible after scrolling.
6. After 3 loops with no visual progress, stop and ask the user.
7. Respect session continuity preference: if asked to preserve current context, use a **new tab** (not new window).
8. During long flows, send short progress pings (avoid silent multi-step stretches).

## Success Criteria

Before attaching file:
- Chat header shows target name (e.g., `Romeo (You)`).

Before sending file:
- Attachment preview is visible in composer.
- Send arrow/button is visible.

After sending:
- New outgoing file bubble appears in chat with recent timestamp.

## Procedure

1. Look: screenshot.
2. If target chat row is visible, click row center.
3. Verify header changed to target chat.
4. Open Explorer with APK selected (or copy file from known path).
5. Paste into WhatsApp (`Ctrl+V`).
6. Verify attachment preview appears.
7. Click send arrow.
8. Verify outgoing file bubble appears.

## Coordinate Discipline

Screenshots are downscaled. Convert screenshot coords to real screen coords before clicking:
- `realX = shotX * (virtualWidth / imageWidth)`
- `realY = shotY * (virtualHeight / imageHeight)`

Preferred: use helper script to avoid manual math mistakes:
- `scripts/click-from-shot.ps1 -ShotPath <shot> -ShotX <x> -ShotY <y>`

If uncertain, click conservative center of the intended row/button and re-verify immediately.
