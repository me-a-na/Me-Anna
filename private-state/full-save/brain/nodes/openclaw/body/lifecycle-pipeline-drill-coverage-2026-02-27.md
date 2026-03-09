---
id: openclaw/body/lifecycle-pipeline-drill-coverage-2026-02-27
title: Lifecycle pipeline drill added and passing in hardening suite
kind: Decision
status: active
scope: project
tags: [openclaw, body, lifecycle, hardening, animation]
created_at: 2026-02-27T00:30:10Z
updated_at: 2026-02-27T00:32:55.514Z
confidence: 0.87
sources: [workspace-edits, tool-verification]
---

# Lifecycle pipeline enforcement evidence (2026-02-27)

Added a dedicated hardening drill `lifecycle_pipeline` in `brain/tools/body_v1_hardening_report.py`.

## What it verifies

- Forced heartbeat tick writes a `plan_runs` row.
- `evidence_refs` rows are persisted and linked to the run.
- `plan_runs.evidence_refs_json` matches persisted evidence ref IDs.
- `future_plans` lifecycle fields (`last_run_at`, `last_status`, `run_count`) are updated.
- core `body_state` keys are present/updated (`budgets`, `quiescence`, `soak_state`, `plan_novelty`, `rate_limit`, `constitution_state`).
- persisted execution context metadata stays `body_v1` with session key in run result/evidence metadata.

## Validation

- Hardening report PASS with lifecycle drill included:
  - `brain/_state/reports/body-v1-hardening-report-2026-02-27_002947.json`

## Related docs updated

- `docs/ANIMATION_CHECKLIST.md`
- `docs/BODY_V1_KICKOFF.md`
- `TASKLIST.md`
