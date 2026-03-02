# Headvoice M1 Schema + CI Hardening (2026-03-02)

## Scope

Implement GPT-Pro hardening follow-up for headvoice/mailbox on `me-anna` promotion worktree:

1. Enforce JSON schema at inbox/outbox boundaries.
2. Emit bounded diagnostics on schema failure.
3. Preserve advisory-only authority split (`headvoice` suggests, main decides/executes).
4. Add deterministic CI harness coverage.

## Code Changes

- `brain/tools/headvoice_mailbox_tick.py`
  - Added inbox/outbox schema guards (`validate_mailbox_object`).
  - Added outbox emission gate (`emit_outbox_packet`).
  - Added bounded diagnostic emission (`headvoice_diagnostic_v1`) on schema faults.
  - Added schema issue fingerprint dedupe in `meta.json` to avoid diagnostic floods.
  - Tick now returns `status=FAIL` when schema validation fails.
  - Added `schemaIssue` payload in tick result + runlog rows.
- `brain/tools/headvoice_mailbox_selftest.py`
  - Expanded deterministic suite to include:
    - schema failure emits diagnostic once
    - repeated same schema failure dedupes (no outbox flood)
- `brain/tools/headvoice_query_append.py`
  - Added/retained bounded helper for `headvoice_query_v1` inbox appends.
- `brain/tools/body_v1_tick_once.py`
  - Added `headvoiceMainPromptLoaderPath` payload support in `run_headvoice_mailbox_tick` invocation.
  - Included headvoice contract/consumption artifacts in evidence paths.
  - Existing WARN degradation + `headvoice_tick_failed` signal behavior preserved.
- `brain/tools/body_v1_seed_plans.py`
  - Added default `headvoiceMainPromptLoaderPath` field for `internal_voice_tick` payload.
- `docs/HEADVOICE_DFN_PROTOCOL.md`
  - Updated protocol docs for schema gate + diagnostics + CI/selftest coverage.
- `.github/workflows/headvoice-mailbox-ci.yml`
  - Added minimal workflow running py_compile + deterministic selftest.
- `TASKLIST.md`
  - Marked M1 schema/CI hardening complete.

## Validation Evidence

Executed in worktree:

```powershell
python -m py_compile "brain/tools/headvoice_mailbox_tick.py" "brain/tools/headvoice_mailbox_selftest.py" "brain/tools/headvoice_query_append.py" "brain/tools/body_v1_tick_once.py" "brain/tools/body_v1_seed_plans.py"
python "brain/tools/headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace\_tmp\enforce-headvoice-me-anna"
```

Selftest result: `status=PASS`, `passed=9/9`, including schema-failure and dedupe checks.
