---
id: openclaw/council-layer-c2-contract-guard-increment-2026-02-27
title: "Council layer increment: transcript contract guard helper added"
kind: Scratch
status: active
scope: project
tags: [openclaw, council-layer, c2, validation]
created_at: 2026-02-27T08:08:00Z
updated_at: 2026-02-27T08:10:00Z
confidence: 0.87
ttl_days: 30
sources: [docs/POST_V1_EXPANSION_PLAN.md, docs/COUNCIL_TRANSCRIPT_SCHEMA.md, brain/tools/council_transcript_contract_check.py]
---

## Increment Summary

Executed one safe increment toward the highest-priority unfinished objective (optional council layer):
- Added `brain/tools/council_transcript_contract_check.py` to validate council envelope schema and denylist rules.
- Added sample transcripts for bounded check runs:
  - `brain/scratch/openclaw/council_contract_sample_valid_2026-02-27.json`
  - `brain/scratch/openclaw/council_contract_sample_invalid_2026-02-27.json`
- Synced docs:
  - `docs/POST_V1_EXPANSION_PLAN.md` (C2 progress note)
  - `docs/COUNCIL_TRANSCRIPT_SCHEMA.md` (validation helper usage)

## Validation Evidence

Commands executed:
1. `python brain/tools/council_transcript_contract_check.py brain/scratch/openclaw/council_contract_sample_valid_2026-02-27.json`
   - Result: `PASS` (exit 0)
2. `python brain/tools/council_transcript_contract_check.py brain/scratch/openclaw/council_contract_sample_invalid_2026-02-27.json`
   - Result: `FAIL` with denylist reason (`brain/_state/...`) (exit 1, expected)

Scope changed: tooling + docs + scratch samples only; no gateway/soak/server/process lifecycle actions.

## Next Action

Start bounded C2 transport skeleton in `brain/tools/` (dry-run only), then validate:
- valid roundtrip envelope audit
- explicit rejection path for denylisted payload
- correlation-id logging in audit output
