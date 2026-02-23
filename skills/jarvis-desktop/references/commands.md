# Jarvis Desktop Commands (Windows)

## Screenshot (vision)

Capture full virtual screen and print the output path.

Default behavior is token-friendly:
- saves as **PNG**
- downscales to **MaxWidth 1280**

```
powershell -ExecutionPolicy Bypass -File "<skill>/scripts/screenshot.ps1"
```

Optional: pass custom output path / size:

```
powershell -ExecutionPolicy Bypass -File "<skill>/scripts/screenshot.ps1" -OutPath "C:\Temp\shot.png" -MaxWidth 1400
```

If you need original full width, set `-MaxWidth 0`.

## Control (AutoHotkey v2)

All control commands go through `control.ps1`, which locates AutoHotkey v2 and runs `control.ahk`.

```
powershell -ExecutionPolicy Bypass -File "<skill>/scripts/control.ps1" -Command <cmd> -CommandArgs <args...>
```

### Commands

- `click x y [button] [count]`
  - Example: `-Command click -CommandArgs 960,540,Left,1`

- `move x y`
  - Example: `-Command move -CommandArgs 100,100`

- `type <text>`
  - Example: `-Command type -CommandArgs "hello world"`

- `keys <ahk-keys>`
  - Example: `-Command keys -CommandArgs "!{F4}"` (Alt+F4)

- `start`
  - Example: `-Command start`

- `search <text>`
  - Example: `-Command search -CommandArgs "chrome"`

- `run <target>`
  - Example: `-Command run -CommandArgs "https://youtube.com"`

- `activate <window-title>`
  - Example: `-Command activate -CommandArgs "Chrome"`

- `sleep <ms>`
  - Example: `-Command sleep -CommandArgs 500`

## Shot-to-click helper (recommended)

Convert screenshot coordinates to real-screen click automatically:

```
powershell -ExecutionPolicy Bypass -File "<skill>/scripts/click-from-shot.ps1" -ShotPath "C:\path\shot.png" -ShotX 88 -ShotY 164
```

Optional params:
- `-Button Left|Right|Middle`
- `-Count 1|2|...`

## Notes

- Coordinates passed to `click/move` are **real screen coordinates** (virtual screen across monitors).
- Screenshot images are downscaled by default; convert before clicking:
  - `realX = shotX * (virtualWidth / imageWidth)`
  - `realY = shotY * (virtualHeight / imageHeight)`
- Use `keys` for hotkeys like `^l` (Ctrl+L), `^t` (new tab), `!{Tab}` (Alt+Tab), `#{d}` (Win+D).
- Prefer a strict **look → act → verify** loop (one UI action per loop).
