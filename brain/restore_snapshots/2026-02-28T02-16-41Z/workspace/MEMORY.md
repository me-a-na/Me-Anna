# MEMORY.md - Curated Long-Term Anchors (ME-ANNA)

Use this file for stable, high-value context only.

## Durable Facts

- ME-ANNA is the fastlane execution branch (`me-anna`).
- ADAMU (`jarvis`) is control-lane rollback anchor.
- Runtime state is intentionally not in git (`brain/_state/*`, DB/log/jsonl artifacts).

## Operational Laws

- Strict gate PASS is required before declaration.
- Never cross-merge runtime state across lanes.
- Preserve active soak/gateway/server processes unless explicit stop is requested.

## Source of Truth

- Detailed durable memory: `brain/nodes/**`
- Short-lived notes: `brain/scratch/**`
- Full runbook: `docs/OPERATIONS_A_TO_Z.md`
