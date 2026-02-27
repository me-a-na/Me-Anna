---
id: openclaw/ops/session-rollup-no-spam-and-full-brain-restore-2026-02-28
title: Session rollup no-spam trigger + FULL_BRAIN snapshot/restore tooling
kind: Scratch
status: active
scope: project
tags: [openclaw, ops, autosave, restore, continuity]
created_at: 2026-02-27T22:18:00Z
updated_at: 2026-02-27T22:18:00Z
ttl_days: 30
promote_hint: true
confidence: 0.9
sources: [tool-output, cron, docs]
---

# Summary

Implemented operator-requested continuity hardening:

1) Session rollup autosave moved to 5-minute check cadence with no-spam trigger:
- save only on new assistant replies (`--trigger-mode assistant`)
- no-op when idle (`saved=false` treated OK)
- cron `023cc38b-a509-46eb-af24-81d521aa3913` updated.

2) FULL_BRAIN restore mode implemented:
- `brain/tools/full_brain_snapshot.py`
- `brain/tools/full_brain_restore.py`
- safe default excludes secrets unless explicit `--include-secrets`
- redacted config emitted for diagnostics.

3) Scheduled safe snapshots:
- cron `326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb` (`full-brain-snapshot-safe`)
- every 30 minutes, assistant-activity trigger, no-op when idle.

4) Comparison report for choosing route:
- `brain/tools/learning_compare_report.py`
- current winner report emitted from router eval metrics.

## Validation

- `session_rollup.py` forced save PASS and idle no-op PASS.
- forced run of rollup cron PASS with no-op summary.
- `full_brain_snapshot.py` dry-run PASS and safe snapshot PASS (non-secret, local path).
- `full_brain_restore.py` dry-run PASS against generated snapshot.
- forced run of full-brain-snapshot cron PASS with no-op summary.
