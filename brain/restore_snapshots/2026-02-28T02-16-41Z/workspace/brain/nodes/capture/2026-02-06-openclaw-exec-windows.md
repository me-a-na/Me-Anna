---
id: capture/2026-02-06-openclaw-exec-windows
kind: Decision
status: active
tags: [openclaw, exec, windows, powershell]
created_at: 2026-02-06T19:30:00Z
updated_at: 2026-02-06T21:46:13.399Z
sources: [user]
---

# Windows exec constraints

Decision (user):

- On this Windows machine, OpenClaw exec runs **PowerShell 5.1**.
- Never use `&&` or `cd /d`.
- When using exec, set the tool's `workdir` instead of `cd`.
- Use PowerShell syntax with `;` and cmdlets like `Set-Location`, `Get-ChildItem`, `Select-String`.
- Do not use Bash heredoc patterns like `python - <<'PY'` in exec; use `python -c` or a temp `.py` script.
- Verify optional binaries before use (example: `Get-Command ffmpeg`) to avoid repeated command-not-found failures.
- Prefer `read` / `memory_search` over `exec` when possible.
