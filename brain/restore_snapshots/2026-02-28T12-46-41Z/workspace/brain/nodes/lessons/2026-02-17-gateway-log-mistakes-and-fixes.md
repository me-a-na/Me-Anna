---
id: lessons/2026-02-17-gateway-log-mistakes-and-fixes
title: Gateway log mistakes and prevention rules (PowerShell + tools)
kind: Scratch
status: active
scope: general
tags: [lesson, gateway, logs, powershell, tooling]
created_at: 2026-02-17T21:55:00Z
updated_at: 2026-02-22T17:36:56.096Z
confidence: 0.96
sources: [gateway-logs, user]
---

# Gateway log mistakes and prevention rules

Observed repeated failures:
- `read tool called without path` warnings caused by `file_path` alias arriving before normalization.
- PowerShell inline quoting errors (`string terminator`, malformed `foreach`, malformed `$()` interpolation).
- Wrong path assumptions (`vendor/openclaw-src/src/gateway` does not exist in this workspace).
- Command availability assumption (`rg` missing on this Windows host).
- Windows shell invocation issue (`gradlew.bat` must be invoked as `./gradlew.bat` in PowerShell).
- `edit` tool misuse (`newText` missing).

Enforced rules:
1. For complex PowerShell logic, write a temporary `.ps1` and execute it, instead of long one-liners.
2. For `read`/`write`/`edit`, always send explicit `path` (Claude aliases like `file_path` are accepted but canonical `path` is preferred).
3. Verify path existence before recursive scans.
4. Use platform-safe fallbacks when tools are missing (e.g., `Select-String` instead of `rg`).
5. On Windows PowerShell, run local scripts with `./` prefix when needed.
6. For `edit`, always send explicit `oldText` + `newText` payload.
7. Check gateway logs during long runs and summarize errors immediately.
8. Never use Bash heredoc syntax in PowerShell (avoid `python - <<'PY'`); use `python -c` or a temp `.py` file.
9. Before ffmpeg-based commands, verify dependency availability with `Get-Command ffmpeg`.
