---
name: jarvis-desktop
description: "Default Windows desktop operation skill ('use pc'). Use for any request that requires seeing or controlling the local PC UI: opening apps/sites, navigating windows, clicking buttons, typing, file transfer flows, and end-to-end desktop task execution with screenshot verification."
---

# Jarvis Desktop (Windows)

## Purpose

Run desktop tasks reliably with a strict **look → act → verify** loop.
Treat this as the default skill for "use the PC" requests.

## Core Loop (mandatory)

1. **Look**: take screenshot.
2. **Extract clues** from screenshot (only what matters to current task):
   - target visible? (window/chat/button/file)
   - progress marker visible? (state changed vs previous step)
   - blocker visible? (popup, wrong tab, missing focus, timeout)
3. **Act**: perform **one UI action only**.
4. **Verify**: take screenshot and confirm progress.
5. Repeat until goal complete.

Hard rules:
- If target is visible, **click it directly**.
- Avoid recovery hotkeys/search unless the target is not visible.
- After 3 no-progress loops, stop and ask user.
- Do not chain multiple unrelated actions in one step.

## Screenshot Policy

- Use minimal usable screenshot size by default (see `scripts/screenshot.ps1`).
- Keep frequent screenshots for reliability, but avoid oversized captures.
- Convert coordinates from downscaled image to real screen before clicking.

Formula:
- `realX = shotX * (virtualWidth / imageWidth)`
- `realY = shotY * (virtualHeight / imageHeight)`

## Action Selection Priority

1. Direct click on visible target.
2. Focus/activate correct window.
3. Small navigation step (scroll/tab switch).
4. Search/hotkeys as fallback.

## Safety

Ask before destructive or external-impact actions (delete/close unsaved/send to third parties/purchases).

## References

- `references/commands.md` → command syntax + coordinate notes
- `references/running-pc-loop.md` → clue extraction + loop discipline
- `references/whatsapp-send-apk.md` → deterministic WhatsApp file send flow
