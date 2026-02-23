# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

### Automation

- AutoHotkey v2: C:\Users\Ceausexu\AppData\Local\Programs\AutoHotkey\v2\AutoHotkey64.exe

### Windows exec guardrails (learned)

- Prefer temporary `.ps1` scripts over long inline PowerShell one-liners (fewer quoting/parser failures).
- Always pass explicit `file_path` to `read`.
- Verify path exists before `Get-ChildItem` recursion.
- Use `Select-String` fallback when `rg` is missing.
- Use `./gradlew.bat` on PowerShell for local Gradle wrapper execution.

Add whatever helps you do your job. This is your cheat sheet.
