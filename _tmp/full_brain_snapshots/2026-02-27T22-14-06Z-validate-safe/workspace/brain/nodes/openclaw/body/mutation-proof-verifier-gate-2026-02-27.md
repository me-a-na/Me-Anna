---
id: openclaw/body/mutation-proof-verifier-gate-2026-02-27
title: Mutation proof verifier gate added to default queue persist path
kind: Decision
status: active
scope: project
tags: [openclaw, body, mutation, verifier, proof, animation]
created_at: 2026-02-27T00:23:31Z
updated_at: 2026-02-27T00:25:43.535Z
confidence: 0.88
sources: [workspace-edits, tool-verification]
---

# Mutation proof verifier gate (2026-02-27)

Implemented second animation capstone slice: proof-carrying verifier enforcement on mutation queue persistence.

## Core changes

- `plan_adopt_mutation(...)` now collects runtime/soak/integrity evidence and returns proof context + evidence refs.
- Added verifier helper path in `body_v1_tick_once.py`:
  - `fetch_evidence_ref_hashes(...)`
  - `verify_mutation_request_proof(...)`
- `run_tick_once(...)` now validates `mutationRequest` against proof verifier before queue persist:
  - requires rollback handle,
  - requires linked evidence refs,
  - requires at least one hashed evidence reference,
  - writes verifier proof payload into run result/mutation request,
  - blocks queue persist on proof failure.

## Validation

- `python -m py_compile` PASS for updated body tools.
- `python brain/tools/body_v1_hardening_report.py --workspace ...` PASS:
  - `brain/_state/reports/body-v1-hardening-report-2026-02-27_002247.json`

## Docs synced

- `docs/ANIMATION_CHECKLIST.md`
- `docs/BODY_V1_KICKOFF.md`
- `docs/OPERATIONS_A_TO_Z.md`
- `TASKLIST.md`

## Repo tooling constraint

- Workspace still blocks git CLI commands (`git commands are disabled in this workspace`).
