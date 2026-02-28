---
id: openclaw/ops/context-drift-explicit-test-2026-02-28
title: Context drift monitor explicit trigger test (safe synthetic workspace)
kind: Scratch
status: active
scope: project
tags: [openclaw, ops, context-drift, test]
created_at: 2026-02-28T00:58:20Z
updated_at: 2026-02-28T00:58:20Z
confidence: 0.95
sources: [tool-output]
promote_hint: false
---

# TEST NOTE (intentional)

This was an intentional, non-destructive test to verify that `context_drift_check.py` can produce `status=DRIFT` on demand.

## Test method

Used an isolated empty workspace so required anchor files are guaranteed missing.

Command:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace\_tmp\context-drift-test"
```

## Expected/Observed

- Expected: `status=DRIFT` with hard issue `required_files_missing:*`
- Observed: PASS (triggered exactly as expected)
- Output included:
  - `status: DRIFT`
  - `hardIssues: required_files_missing:AGENTS.md,SOUL.md,IDENTITY.md,USER.md,TASKLIST.md,docs/OPERATIONS_A_TO_Z.md`

## Safety check after test

Ran normal workspace check immediately after:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\context_drift_check.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Observed: `status=OK` (production monitor behavior unchanged).
