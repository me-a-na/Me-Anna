---
id: openclaw/ops/context-drift-autofix-test-2026-02-28
title: Context drift monitor deterministic auto-fix test (git restore path)
kind: Scratch
status: active
scope: project
tags: [openclaw, ops, context-drift, autofix, test]
created_at: 2026-02-28T01:12:00Z
updated_at: 2026-02-28T01:12:00Z
confidence: 0.95
sources: [tool-output]
promote_hint: false
---

# TEST NOTE (intentional)

This was an intentional test of `--autofix-missing-required` for deterministic recovery.

## Fixture

Created isolated git fixture workspace at:
- `C:\OpenClaw Brain FastLane\workspace\_tmp\context-drift-autofix-fixture`

Seeded required anchors, committed baseline, then removed `SOUL.md`.

## Command

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace\_tmp\context-drift-autofix-fixture" --autofix-missing-required
```

## Expected/Observed

- Expected: auto-fix restores missing tracked anchor from git HEAD and returns `status=OK`.
- Observed:
  - `status: OK`
  - `actions` contained `autofix_required_files_restored`
  - `metrics.autofix.restored` included `SOUL.md`

## Safety

- Test executed only in isolated `_tmp` fixture.
- Production workspace files were not deleted/edited for this test.
