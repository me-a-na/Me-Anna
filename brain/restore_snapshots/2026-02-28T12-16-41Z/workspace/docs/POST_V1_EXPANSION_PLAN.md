# Post-v1 Expansion Plan (Phase-C + Cognitive Loop + MCP)

Last updated: 2026-02-28 (Europe/Bucharest)

## Objective

Close the remaining Post-v1 expansion items in a strict, evidence-first sequence without violating fastlane safety constraints, including the persistent cognitive-loop (inner-monologue emulation) track requested as next main step.

## Remaining Items

1. Phase-C autonomy contract execution (`docs/PHASE_C_AUTONOMY_CONTRACT.md`) with bounded safety envelope.
2. Persistent cognitive loop rollout (`docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`) to emulate continuous inner-drive/reflection behavior safely.
3. MCP enablement after autonomy + cognitive-loop checkpoints remain green.

## Execution Order (Locked)

1. Council layer design + bounded implementation. *(completed)*
2. Council layer validation and rollback drill. *(completed)*
3. SQLite-first convergence + Phase-B authority activation (`docs/SQLITE_CONVERGENCE_PRIORITY_PLAN.md`). *(completed)*
4. Phase-C autonomy contract execution (`docs/PHASE_C_AUTONOMY_CONTRACT.md`). *(active)*
5. Persistent cognitive loop rollout (`docs/PERSISTENT_COGNITIVE_LOOP_PLAN.md`). *(active; requested as next main step)*
6. MCP enablement design review and allowlist scope. *(already drafted; keep frozen until step 5 checkpoints PASS)*
7. MCP staged enablement with validation pack.

MCP work does **not** start before council layer reaches PASS, SQLite/Phase-B checkpoints stay green, Phase-C checkpoints remain satisfied, and cognitive-loop stage gates are green (unless explicit operator override is recorded).

## Council Layer - Slice Plan

### Slice C1: Contract and transcript schema
- Define neutral transcript bus schema (message envelope, correlation id, origin lane, timestamp, integrity hash).
- Define explicit denylist for runtime-state payloads.
- Add docs for lane-isolation guardrails.

Acceptance:
- Schema doc committed.
- Sample transcript artifacts validated against schema.
- No runtime-state paths permitted by contract.

### Slice C2: Transport and gating hooks
- Implement bounded transport in `brain/tools/` with explicit lane targeting.
- Add guard to block non-allowlisted payload classes.
- Add dry-run mode and audit log output.
- Progress (2026-02-27): contract guard helper added: `brain/tools/council_transcript_contract_check.py`.
- Progress (2026-02-27): dry-run transport/audit helper added: `brain/tools/council_transcript_bus.py` (accept path + denylist rejection path verified).
- Progress (2026-02-27): deterministic roundtrip harness added: `brain/tools/council_roundtrip_dryrun.py` (proposal `me-anna -> jarvis` + ack `jarvis -> me-anna` dry-run PASS with audit reports).

Acceptance:
- Dry-run roundtrip succeeds between lanes (no side effects).
- Non-allowlisted payload is rejected with explicit error.
- Audit logs include correlation ids and lane ids.

### Slice C3: Validation and rollback
- Run controlled council exchange drills.
- Verify no contamination in `brain/_state/*` across lanes.
- Execute rollback drill to previous known-good behavior.
- Progress (2026-02-27): preflight roundtrip drill PASS via `brain/tools/council_roundtrip_dryrun.py` (proposal + ack accepted in dry-run, correlation preserved, audit artifacts written).
- Progress (2026-02-27): C3 preflight validation rerun + DB integrity PASS captured in `brain/scratch/openclaw/council/c3-preflight-validation-increment-2026-02-27.md`.
- Progress (2026-02-27): C3 closeout evidence pack captured (validation + rollback PASS) in `brain/scratch/openclaw/council/c3-closeout-evidence-increment-2026-02-27.md`.

Acceptance:
- Validation report in `brain/_state/reports` with PASS.
- Rollback drill report with PASS.
- Tasklist checkbox updated only after both PASS artifacts exist.

## MCP Enablement - Entry Gate

MCP work starts only when all are true:
- Council layer PASS (C1-C3).
- No new continuity/security regressions in recent validation window.
- Explicit allowed MCP scope documented (tools, permissions, rollout stage).

## Validation Pack (for each implementation slice)

- Targeted unit/contract checks for changed scripts.
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`
- If scheduler/body code touched: relevant body hardening drills.
- Evidence note in `brain/scratch/` with command outputs and next action.

## Stop Conditions

Stop and mark BLOCKED when:
- Any change requires cross-lane runtime-state merge.
- Any gate check fails twice without a safe minimal remediation path.
- Required lane endpoints are unavailable for more than one cycle.
